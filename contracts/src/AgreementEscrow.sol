// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {Ownable, Pausable, ReentrancyGuard} from "./SecurityBase.sol";

/**
 * @title AgreementEscrow
 * @notice Two-party agreement anchoring, dual signatures, optional native-token
 *         escrow, release/refund, and dispute arbitration.
 * @dev Only stores contentHash (SHA-256/keccak256 of encrypted agreement). Never stores PII.
 */
contract AgreementEscrow is Ownable, Pausable, ReentrancyGuard {
    enum State {
        Draft,
        Active,
        Funded,
        Disputed,
        Released,
        Refunded,
        Cancelled
    }

    struct Agreement {
        bytes32 contentHash;
        address partyA;
        address partyB;
        address arbitrator;
        uint256 escrowAmount;
        bool partyASigned;
        bool partyBSigned;
        State state;
        uint64 createdAt;
        uint64 updatedAt;
    }

    uint256 public agreementCount;
    mapping(uint256 => Agreement) private _agreements;

    error InvalidParties();
    error InvalidHash();
    error AgreementNotFound(uint256 id);
    error NotParty(address caller);
    error NotArbitrator(address caller);
    error InvalidState(State current, State expected);
    error AlreadySigned(address signer);
    error ZeroEscrow();
    error TransferFailed();

    event AgreementCreated(
        uint256 indexed id,
        bytes32 indexed contentHash,
        address indexed partyA,
        address partyB,
        address arbitrator
    );
    event AgreementSigned(uint256 indexed id, address indexed signer, State newState);
    event EscrowFunded(uint256 indexed id, address indexed funder, uint256 amount);
    event EscrowReleased(uint256 indexed id, address indexed recipient, uint256 amount);
    event EscrowRefunded(uint256 indexed id, address indexed recipient, uint256 amount);
    event DisputeOpened(uint256 indexed id, address indexed opener, bytes32 evidenceHash);
    event DisputeResolved(uint256 indexed id, address indexed arbitrator, bool releasedToB, uint256 amount);
    event AgreementCancelled(uint256 indexed id, address indexed by);

    constructor(address initialOwner) Ownable(initialOwner) {}

    function createAgreement(
        bytes32 contentHash,
        address partyB,
        address arbitrator
    ) external whenNotPaused returns (uint256 id) {
        if (contentHash == bytes32(0)) revert InvalidHash();
        if (partyB == address(0) || partyB == msg.sender) revert InvalidParties();

        agreementCount += 1;
        id = agreementCount;

        address effectiveArbitrator = arbitrator == address(0) ? owner() : arbitrator;

        _agreements[id] = Agreement({
            contentHash: contentHash,
            partyA: msg.sender,
            partyB: partyB,
            arbitrator: effectiveArbitrator,
            escrowAmount: 0,
            partyASigned: true,
            partyBSigned: false,
            state: State.Draft,
            createdAt: uint64(block.timestamp),
            updatedAt: uint64(block.timestamp)
        });

        emit AgreementCreated(id, contentHash, msg.sender, partyB, effectiveArbitrator);
        emit AgreementSigned(id, msg.sender, State.Draft);
    }

    function signAgreement(uint256 id) external whenNotPaused {
        Agreement storage ag = _getExisting(id);
        if (ag.state != State.Draft) revert InvalidState(ag.state, State.Draft);

        if (msg.sender == ag.partyA) {
            if (ag.partyASigned) revert AlreadySigned(msg.sender);
            ag.partyASigned = true;
        } else if (msg.sender == ag.partyB) {
            if (ag.partyBSigned) revert AlreadySigned(msg.sender);
            ag.partyBSigned = true;
        } else {
            revert NotParty(msg.sender);
        }

        if (ag.partyASigned && ag.partyBSigned) {
            ag.state = State.Active;
        }
        ag.updatedAt = uint64(block.timestamp);
        emit AgreementSigned(id, msg.sender, ag.state);
    }

    function fundEscrow(uint256 id) external payable whenNotPaused nonReentrant {
        Agreement storage ag = _getExisting(id);
        if (ag.state != State.Active) revert InvalidState(ag.state, State.Active);
        if (msg.sender != ag.partyA) revert NotParty(msg.sender);
        if (msg.value == 0) revert ZeroEscrow();

        ag.escrowAmount = msg.value;
        ag.state = State.Funded;
        ag.updatedAt = uint64(block.timestamp);
        emit EscrowFunded(id, msg.sender, msg.value);
    }

    function releaseEscrow(uint256 id) external whenNotPaused nonReentrant {
        Agreement storage ag = _getExisting(id);
        if (ag.state != State.Funded) revert InvalidState(ag.state, State.Funded);
        if (msg.sender != ag.partyA) revert NotParty(msg.sender);

        uint256 amount = ag.escrowAmount;
        ag.escrowAmount = 0;
        ag.state = State.Released;
        ag.updatedAt = uint64(block.timestamp);

        emit EscrowReleased(id, ag.partyB, amount);
        (bool ok, ) = ag.partyB.call{value: amount}("");
        if (!ok) revert TransferFailed();
    }

    function openDispute(uint256 id, bytes32 evidenceHash) external whenNotPaused {
        Agreement storage ag = _getExisting(id);
        if (ag.state != State.Funded && ag.state != State.Active) {
            revert InvalidState(ag.state, State.Funded);
        }
        if (msg.sender != ag.partyA && msg.sender != ag.partyB) revert NotParty(msg.sender);

        ag.state = State.Disputed;
        ag.updatedAt = uint64(block.timestamp);
        emit DisputeOpened(id, msg.sender, evidenceHash);
    }

    function resolveDispute(uint256 id, bool releaseToPartyB) external whenNotPaused nonReentrant {
        Agreement storage ag = _getExisting(id);
        if (ag.state != State.Disputed) revert InvalidState(ag.state, State.Disputed);
        if (msg.sender != ag.arbitrator) revert NotArbitrator(msg.sender);

        uint256 amount = ag.escrowAmount;
        ag.escrowAmount = 0;
        ag.state = releaseToPartyB ? State.Released : State.Refunded;
        ag.updatedAt = uint64(block.timestamp);

        address recipient = releaseToPartyB ? ag.partyB : ag.partyA;
        emit DisputeResolved(id, msg.sender, releaseToPartyB, amount);

        if (amount > 0) {
            if (releaseToPartyB) {
                emit EscrowReleased(id, recipient, amount);
            } else {
                emit EscrowRefunded(id, recipient, amount);
            }
            (bool ok, ) = recipient.call{value: amount}("");
            if (!ok) revert TransferFailed();
        }
    }

    function cancelDraft(uint256 id) external {
        Agreement storage ag = _getExisting(id);
        if (ag.state != State.Draft) revert InvalidState(ag.state, State.Draft);
        if (msg.sender != ag.partyA && msg.sender != ag.partyB) revert NotParty(msg.sender);

        ag.state = State.Cancelled;
        ag.updatedAt = uint64(block.timestamp);
        emit AgreementCancelled(id, msg.sender);
    }

    function getAgreement(uint256 id) external view returns (Agreement memory) {
        return _getExisting(id);
    }

    function _getExisting(uint256 id) internal view returns (Agreement storage ag) {
        ag = _agreements[id];
        if (ag.createdAt == 0) revert AgreementNotFound(id);
    }
}
