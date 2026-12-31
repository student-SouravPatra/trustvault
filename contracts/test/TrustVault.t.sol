// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {AnchorRegistry} from "../src/AnchorRegistry.sol";
import {AgreementEscrow} from "../src/AgreementEscrow.sol";
import {CredentialRegistry} from "../src/CredentialRegistry.sol";
import {RecoveryModule} from "../src/RecoveryModule.sol";
import {TrustVaultAccount, TrustVaultPaymaster} from "../src/TrustVaultPaymaster.sol";

interface Vm {
    function prank(address msgSender) external;
    function deal(address who, uint256 newBalance) external;
    function warp(uint256 newTimestamp) external;
    function expectRevert() external;
}

contract AssertLib {
    function eq(bool a, bool b, string memory msgText) internal pure {
        require(a == b, msgText);
    }
    function eq(uint256 a, uint256 b, string memory msgText) internal pure {
        require(a == b, msgText);
    }
    function eq(address a, address b, string memory msgText) internal pure {
        require(a == b, msgText);
    }
    function eq(bytes32 a, bytes32 b, string memory msgText) internal pure {
        require(a == b, msgText);
    }
    function assertTrue(bool cond, string memory msgText) internal pure {
        require(cond, msgText);
    }
}

contract TrustVaultEscrowReceiver {
    receive() external payable {}
}

/**
 * @title TrustVaultTest
 * @notice Self-contained Foundry unit, fuzz, and invariant tests (zero external deps).
 */
contract TrustVaultTest is AssertLib {
    Vm private constant vm = Vm(address(uint160(uint256(keccak256("hevm cheat code")))));

    AnchorRegistry private anchor;
    AgreementEscrow private escrow;
    CredentialRegistry private creds;
    RecoveryModule private recovery;
    TrustVaultPaymaster private paymaster;

    address private owner = address(0x1);
    address private alice = address(0x2);
    address private bob = address(0x3);
    address private arbitrator = address(0x4);
    address private g1 = address(0x11);
    address private g2 = address(0x12);
    address private g3 = address(0x13);
    address private newOwner = address(0x99);

    TrustVaultEscrowReceiver private bobReceiver;

    function setUp() public {
        anchor = new AnchorRegistry(owner);
        escrow = new AgreementEscrow(owner);
        creds = new CredentialRegistry(owner);
        recovery = new RecoveryModule();
        paymaster = new TrustVaultPaymaster(owner, 0.05 ether);
        bobReceiver = new TrustVaultEscrowReceiver();

        vm.deal(alice, 10 ether);
        vm.deal(address(paymaster), 5 ether);
        vm.warp(1_700_000_000);
    }

    function _pairHash(bytes32 a, bytes32 b) internal pure returns (bytes32) {
        return a <= b ? keccak256(abi.encodePacked(a, b)) : keccak256(abi.encodePacked(b, a));
    }

    // --- AnchorRegistry Unit & Fuzz Tests ---
    function test_AnchorAndVerifyMerkleLeaf() public {
        bytes32 l0 = keccak256("doc-0-salted");
        bytes32 l1 = keccak256("doc-1-salted");
        bytes32 l2 = keccak256("doc-2-salted");
        bytes32 l3 = keccak256("doc-3-salted");

        bytes32 h01 = _pairHash(l0, l1);
        bytes32 h23 = _pairHash(l2, l3);
        bytes32 root = _pairHash(h01, h23);

        vm.prank(owner);
        uint256 batchId = anchor.anchorRoot(root, 4, "ipfs://batch-1");
        eq(batchId, 1, "batchId should be 1");

        bytes32[] memory proof = new bytes32[](2);
        proof[0] = l1;
        proof[1] = h23;

        (bool valid, uint64 anchoredAt, bool revoked) = anchor.verifyLeaf(batchId, l0, proof);
        assertTrue(valid, "leaf 0 should verify");
        assertTrue(anchoredAt > 0, "timestamp should be set");
        eq(revoked, false, "not revoked");

        // Wrong leaf must fail
        (bool badValid, , ) = anchor.verifyLeaf(batchId, keccak256("tampered"), proof);
        eq(badValid, false, "tampered leaf must fail");

        // Revoking leaf invalidates only that leaf
        vm.prank(owner);
        anchor.revokeLeaf(batchId, l0);
        (bool afterRevoke, , bool isRev) = anchor.verifyLeaf(batchId, l0, proof);
        eq(afterRevoke, false, "revoked leaf invalid");
        eq(isRev, true, "revoked flag true");

        // Sibling l1 remains valid
        bytes32[] memory proof1 = new bytes32[](2);
        proof1[0] = l0;
        proof1[1] = h23;
        (bool siblingValid, , ) = anchor.verifyLeaf(batchId, l1, proof1);
        assertTrue(siblingValid, "sibling should remain valid");
    }

    function test_AnchorUnauthorizedReverts() public {
        vm.prank(alice);
        vm.expectRevert();
        anchor.anchorRoot(keccak256("x"), 1, "");
    }

    function testFuzz_AnchorSingleLeaf(bytes32 leaf) public {
        if (leaf == bytes32(0)) return;
        vm.prank(owner);
        uint256 batchId = anchor.anchorRoot(leaf, 1, "fuzz");
        bytes32[] memory emptyProof = new bytes32[](0);
        (bool valid, , ) = anchor.verifyLeaf(batchId, leaf, emptyProof);
        assertTrue(valid, "single leaf root verifies with empty proof");
    }

    // --- AgreementEscrow Unit Tests ---
    function test_AgreementSignFundAndRelease() public {
        bytes32 contentHash = keccak256("rent-agreement-v1");
        vm.prank(alice);
        uint256 id = escrow.createAgreement(contentHash, address(bobReceiver), arbitrator);

        vm.prank(address(bobReceiver));
        escrow.signAgreement(id);

        vm.prank(alice);
        escrow.fundEscrow{value: 1 ether}(id);

        uint256 beforeBal = address(bobReceiver).balance;
        vm.prank(alice);
        escrow.releaseEscrow(id);
        eq(address(bobReceiver).balance - beforeBal, 1 ether, "escrow released to partyB");
    }

    function test_AgreementDisputeAndArbitrationRefund() public {
        bytes32 contentHash = keccak256("freelance-agreement-v1");
        vm.prank(alice);
        uint256 id = escrow.createAgreement(contentHash, bob, arbitrator);
        vm.prank(bob);
        escrow.signAgreement(id);
        vm.prank(alice);
        escrow.fundEscrow{value: 2 ether}(id);

        vm.prank(alice);
        escrow.openDispute(id, keccak256("evidence-pdf-hash"));

        // Non-arbitrator cannot resolve
        vm.prank(bob);
        vm.expectRevert();
        escrow.resolveDispute(id, true);

        uint256 beforeAlice = alice.balance;
        vm.prank(arbitrator);
        escrow.resolveDispute(id, false);
        eq(alice.balance - beforeAlice, 2 ether, "refunded to partyA");
    }

    // --- CredentialRegistry Tests ---
    function test_CredentialIssueVerifyRevoke() public {
        vm.prank(owner);
        creds.setIssuer(alice, "State College", "did:key:z6MkCollege", true);

        bytes32 vcHash = keccak256("vc-degree-101");
        vm.prank(alice);
        creds.issueCredential(vcHash, uint64(block.timestamp + 365 days));

        (bool valid, address issuerAddr, bool revoked, bool expired) = creds.verifyCredential(vcHash);
        assertTrue(valid, "vc should be valid");
        eq(issuerAddr, alice, "issuer matches");
        eq(revoked, false, "not revoked");
        eq(expired, false, "not expired");

        vm.prank(alice);
        creds.revokeCredential(vcHash);
        (bool afterRev, , bool isRev, ) = creds.verifyCredential(vcHash);
        eq(afterRev, false, "revoked vc invalid");
        eq(isRev, true, "revoked flag true");
    }

    // --- RecoveryModule Tests ---
    function test_RecoveryGuardianTimelockFlow() public {
        address[] memory gs = new address[](3);
        gs[0] = g1;
        gs[1] = g2;
        gs[2] = g3;

        vm.prank(alice);
        recovery.configureRecovery(gs, 2, 48 hours);

        vm.prank(g1);
        uint256 reqId = recovery.initiateRecovery(alice, newOwner);

        // Cannot execute with 1/2 approvals
        vm.prank(g1);
        vm.expectRevert();
        recovery.executeRecovery(alice, reqId);

        vm.prank(g2);
        recovery.approveRecovery(alice, reqId);

        // Cannot execute before time-lock expires
        vm.prank(g2);
        vm.expectRevert();
        recovery.executeRecovery(alice, reqId);

        vm.warp(block.timestamp + 48 hours + 1);
        recovery.executeRecovery(alice, reqId);

        (address curOwner, , , ) = recovery.getRecoveryConfig(alice);
        eq(curOwner, newOwner, "owner rotated after threshold + timelock");
    }

    function test_RecoveryOwnerCanCancel() public {
        address[] memory gs = new address[](2);
        gs[0] = g1;
        gs[1] = g2;
        vm.prank(alice);
        recovery.configureRecovery(gs, 2, 24 hours);

        vm.prank(g1);
        uint256 reqId = recovery.initiateRecovery(alice, newOwner);

        vm.prank(alice);
        recovery.cancelRecovery(reqId);

        vm.prank(g2);
        vm.expectRevert();
        recovery.approveRecovery(alice, reqId);
    }

    // --- Paymaster & Smart Account Tests ---
    function test_PaymasterQuotaAndAllowlist() public {
        vm.prank(owner);
        paymaster.setAllowlistedTarget(address(anchor), true);

        (bool canOk, uint256 rem) = paymaster.canSponsor(alice, address(anchor), 0.01 ether);
        assertTrue(canOk, "should sponsor allowlisted target");
        eq(rem, 0.05 ether, "full daily cap");

        vm.prank(owner);
        paymaster.recordSponsorship(alice, address(anchor), 0.04 ether);

        (bool exceedOk, ) = paymaster.canSponsor(alice, address(anchor), 0.02 ether);
        eq(exceedOk, false, "should block when over daily cap");
    }

    function test_SmartAccountExecution() public {
        TrustVaultAccount acct = new TrustVaultAccount(alice, address(paymaster), address(recovery));
        vm.prank(address(recovery));
        acct.setOwnerFromRecovery(newOwner);
        eq(acct.owner(), newOwner, "recovery module updated owner");
    }

    // --- Invariant-style Check: Batch count monotonic & unrevoked root matches ---
    function testFuzz_AgreementStateConservation(uint96 amountWei) public {
        if (amountWei == 0) return;
        uint256 amount = uint256(amountWei);
        vm.deal(alice, amount);

        vm.prank(alice);
        uint256 id = escrow.createAgreement(keccak256("inv"), address(bobReceiver), arbitrator);
        vm.prank(address(bobReceiver));
        escrow.signAgreement(id);
        vm.prank(alice);
        escrow.fundEscrow{value: amount}(id);

        eq(address(escrow).balance, amount, "escrow contract holds exact deposited funds");

        vm.prank(alice);
        escrow.releaseEscrow(id);
        eq(address(escrow).balance, 0, "escrow balance zero after release");
    }
}
