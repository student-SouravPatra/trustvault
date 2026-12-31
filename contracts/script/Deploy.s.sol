// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {AnchorRegistry} from "../src/AnchorRegistry.sol";
import {AgreementEscrow} from "../src/AgreementEscrow.sol";
import {CredentialRegistry} from "../src/CredentialRegistry.sol";
import {RecoveryModule} from "../src/RecoveryModule.sol";
import {TrustVaultAccount, TrustVaultPaymaster} from "../src/TrustVaultPaymaster.sol";

interface Vm {
    function startBroadcast() external;
    function stopBroadcast() external;
    function envOr(string calldata name, address defaultValue) external view returns (address);
    function writeFile(string calldata path, string calldata data) external;
    function toString(address value) external pure returns (string memory);
    function toString(uint256 value) external pure returns (string memory);
}

/**
 * @title DeployTrustVault
 * @notice Deploys all TrustVault core contracts and writes deployed addresses to JSON.
 */
contract DeployTrustVault {
    Vm private constant vm = Vm(address(uint160(uint256(keccak256("hevm cheat code")))));

    function run() external {
        address deployer = vm.envOr("DEPLOYER_ADDRESS", msg.sender);
        vm.startBroadcast();

        AnchorRegistry anchorRegistry = new AnchorRegistry(deployer);
        AgreementEscrow agreementEscrow = new AgreementEscrow(deployer);
        CredentialRegistry credentialRegistry = new CredentialRegistry(deployer);
        RecoveryModule recoveryModule = new RecoveryModule();
        TrustVaultPaymaster paymaster = new TrustVaultPaymaster(deployer, 0.05 ether);
        TrustVaultAccount sampleAccount = new TrustVaultAccount(deployer, address(paymaster), address(recoveryModule));

        paymaster.setAllowlistedTarget(address(anchorRegistry), true);
        paymaster.setAllowlistedTarget(address(agreementEscrow), true);
        paymaster.setAllowlistedTarget(address(credentialRegistry), true);
        paymaster.setAllowlistedTarget(address(recoveryModule), true);

        // Register a default demo issuer on local chain
        credentialRegistry.setIssuer(
            deployer,
            "TrustVault Demo University",
            "did:key:z6MktTrustVaultDemoIssuer001",
            true
        );

        vm.stopBroadcast();

        string memory json = string.concat(
            "{\n",
            '  "chainId": ', vm.toString(block.chainid), ",\n",
            '  "anchorRegistry": "', vm.toString(address(anchorRegistry)), '",\n',
            '  "agreementEscrow": "', vm.toString(address(agreementEscrow)), '",\n',
            '  "credentialRegistry": "', vm.toString(address(credentialRegistry)), '",\n',
            '  "recoveryModule": "', vm.toString(address(recoveryModule)), '",\n',
            '  "paymaster": "', vm.toString(address(paymaster)), '",\n',
            '  "sampleAccount": "', vm.toString(address(sampleAccount)), '"\n',
            "}\n"
        );
        vm.writeFile("deployed-addresses.json", json);
    }
}
