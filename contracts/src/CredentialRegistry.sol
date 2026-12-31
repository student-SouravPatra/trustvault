// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {Ownable, Pausable} from "./SecurityBase.sol";

/**
 * @title CredentialRegistry
 * @notice Allow-list of trusted credential issuers (banks, colleges, employers)
 *         and revocation registry for W3C Verifiable Credential hashes.
 */
contract CredentialRegistry is Ownable, Pausable {
    struct Issuer {
        string name;
        string did;
        bool active;
        uint64 registeredAt;
    }

    struct CredentialStatus {
        address issuer;
        uint64 issuedAt;
        uint64 expiresAt;
        bool revoked;
    }

    mapping(address => Issuer) public issuers;
    mapping(bytes32 => CredentialStatus) public credentials;

    error NotActiveIssuer(address caller);
    error CredentialAlreadyExists(bytes32 credentialHash);
    error CredentialNotFound(bytes32 credentialHash);
    error UnauthorizedRevoker(address caller);

    event IssuerRegistered(address indexed issuer, string name, string did, bool active);
    event CredentialIssued(bytes32 indexed credentialHash, address indexed issuer, uint64 expiresAt);
    event CredentialRevoked(bytes32 indexed credentialHash, address indexed by);

    constructor(address initialOwner) Ownable(initialOwner) {}

    function setIssuer(
        address issuer,
        string calldata name,
        string calldata did,
        bool active
    ) external onlyOwner {
        issuers[issuer] = Issuer({
            name: name,
            did: did,
            active: active,
            registeredAt: issuers[issuer].registeredAt == 0
                ? uint64(block.timestamp)
                : issuers[issuer].registeredAt
        });
        emit IssuerRegistered(issuer, name, did, active);
    }

    function issueCredential(bytes32 credentialHash, uint64 expiresAt) external whenNotPaused {
        if (!issuers[msg.sender].active) revert NotActiveIssuer(msg.sender);
        if (credentials[credentialHash].issuedAt != 0) revert CredentialAlreadyExists(credentialHash);

        credentials[credentialHash] = CredentialStatus({
            issuer: msg.sender,
            issuedAt: uint64(block.timestamp),
            expiresAt: expiresAt,
            revoked: false
        });
        emit CredentialIssued(credentialHash, msg.sender, expiresAt);
    }

    function revokeCredential(bytes32 credentialHash) external {
        CredentialStatus storage status = credentials[credentialHash];
        if (status.issuedAt == 0) revert CredentialNotFound(credentialHash);
        if (msg.sender != status.issuer && msg.sender != owner()) {
            revert UnauthorizedRevoker(msg.sender);
        }
        status.revoked = true;
        emit CredentialRevoked(credentialHash, msg.sender);
    }

    function verifyCredential(
        bytes32 credentialHash
    ) external view returns (bool valid, address issuer, bool revoked, bool expired) {
        CredentialStatus memory status = credentials[credentialHash];
        if (status.issuedAt == 0) return (false, address(0), false, false);

        bool isExpired = status.expiresAt != 0 && block.timestamp > status.expiresAt;
        bool isValid = !status.revoked && !isExpired && issuers[status.issuer].active;
        return (isValid, status.issuer, status.revoked, isExpired);
    }
}
