// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {Ownable, Pausable, MerkleProofLib} from "./SecurityBase.sol";

/**
 * @title AnchorRegistry
 * @notice Stores batched Merkle roots of salted, encrypted off-chain document hashes.
 *         Zero personal data (PII) is ever written on-chain.
 * @dev Immutable deployment with Pausable emergency stop (see DECISIONS.md ADR-002).
 */
contract AnchorRegistry is Ownable, Pausable {
    struct Batch {
        bytes32 merkleRoot;
        uint64 anchoredAt;
        uint32 leafCount;
        address issuer;
        bool revoked;
        string metadataCid; // Optional opaque batch reference (never PII)
    }

    uint256 public batchCount;
    mapping(bytes32 => uint256) public rootToBatchId;
    mapping(uint256 => Batch) private _batches;
    mapping(bytes32 => bool) public revokedLeaves;
    mapping(address => bool) public authorizedAnchorers;

    error UnauthorizedAnchorer(address caller);
    error InvalidRoot();
    error RootAlreadyAnchored(bytes32 root);
    error BatchNotFound(uint256 batchId);
    error BatchAlreadyRevoked(uint256 batchId);

    event AnchorerUpdated(address indexed anchorer, bool allowed);
    event RootAnchored(
        uint256 indexed batchId,
        bytes32 indexed merkleRoot,
        address indexed issuer,
        uint32 leafCount,
        uint64 anchoredAt,
        string metadataCid
    );
    event BatchRevoked(uint256 indexed batchId, bytes32 indexed merkleRoot, address indexed by);
    event LeafRevoked(bytes32 indexed leaf, uint256 indexed batchId, address indexed by);

    constructor(address initialOwner) Ownable(initialOwner) {
        authorizedAnchorers[initialOwner] = true;
        emit AnchorerUpdated(initialOwner, true);
    }

    modifier onlyAnchorer() {
        if (!authorizedAnchorers[msg.sender] && msg.sender != owner()) {
            revert UnauthorizedAnchorer(msg.sender);
        }
        _;
    }

    /**
     * @notice Grant or revoke permission for a backend relayer/batcher to anchor roots.
     */
    function setAnchorer(address anchorer, bool allowed) external onlyOwner {
        authorizedAnchorers[anchorer] = allowed;
        emit AnchorerUpdated(anchorer, allowed);
    }

    /**
     * @notice Anchor a new Merkle root representing a batch of salted document hashes.
     * @param merkleRoot Root hash of sorted-pair keccak256 Merkle tree.
     * @param leafCount Number of documents in this batch.
     * @param metadataCid Optional opaque reference string (e.g., IPFS CID of batch manifest).
     * @return batchId Sequential ID assigned to the anchored batch.
     */
    function anchorRoot(
        bytes32 merkleRoot,
        uint32 leafCount,
        string calldata metadataCid
    ) external onlyAnchorer whenNotPaused returns (uint256 batchId) {
        if (merkleRoot == bytes32(0) || leafCount == 0) revert InvalidRoot();
        if (rootToBatchId[merkleRoot] != 0) revert RootAlreadyAnchored(merkleRoot);

        batchCount += 1;
        batchId = batchCount;

        _batches[batchId] = Batch({
            merkleRoot: merkleRoot,
            anchoredAt: uint64(block.timestamp),
            leafCount: leafCount,
            issuer: msg.sender,
            revoked: false,
            metadataCid: metadataCid
        });
        rootToBatchId[merkleRoot] = batchId;

        emit RootAnchored(batchId, merkleRoot, msg.sender, leafCount, uint64(block.timestamp), metadataCid);
    }

    /**
     * @notice Verify whether a document leaf is validly anchored and not revoked.
     * @param batchId ID of the anchored batch.
     * @param leaf Salted encrypted document hash leaf.
     * @param proof Sibling hashes along the Merkle path.
     * @return valid True if batch exists, proof matches root, and neither batch nor leaf is revoked.
     * @return anchoredAt Unix timestamp when the batch was anchored.
     * @return isRevoked True if batch or leaf has been revoked.
     */
    function verifyLeaf(
        uint256 batchId,
        bytes32 leaf,
        bytes32[] calldata proof
    ) external view returns (bool valid, uint64 anchoredAt, bool isRevoked) {
        Batch memory batch = _batches[batchId];
        if (batch.anchoredAt == 0) return (false, 0, false);

        bool matched = MerkleProofLib.verify(proof, batch.merkleRoot, leaf);
        bool revoked = batch.revoked || revokedLeaves[leaf];
        return (matched && !revoked, batch.anchoredAt, revoked);
    }

    /**
     * @notice Revoke an entire batch (only owner or batch issuer).
     */
    function revokeBatch(uint256 batchId) external {
        Batch storage batch = _batches[batchId];
        if (batch.anchoredAt == 0) revert BatchNotFound(batchId);
        if (msg.sender != owner() && msg.sender != batch.issuer) {
            revert UnauthorizedAnchorer(msg.sender);
        }
        if (batch.revoked) revert BatchAlreadyRevoked(batchId);

        batch.revoked = true;
        emit BatchRevoked(batchId, batch.merkleRoot, msg.sender);
    }

    /**
     * @notice Revoke a single document leaf without invalidating other leaves in the batch.
     */
    function revokeLeaf(uint256 batchId, bytes32 leaf) external {
        Batch storage batch = _batches[batchId];
        if (batch.anchoredAt == 0) revert BatchNotFound(batchId);
        if (msg.sender != owner() && msg.sender != batch.issuer) {
            revert UnauthorizedAnchorer(msg.sender);
        }
        revokedLeaves[leaf] = true;
        emit LeafRevoked(leaf, batchId, msg.sender);
    }

    function getBatch(uint256 batchId) external view returns (Batch memory) {
        Batch memory batch = _batches[batchId];
        if (batch.anchoredAt == 0) revert BatchNotFound(batchId);
        return batch;
    }
}
