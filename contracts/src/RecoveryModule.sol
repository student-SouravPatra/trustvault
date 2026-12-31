// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/**
 * @title RecoveryModule
 * @notice Guardian-based M-of-N social recovery with a mandatory time-lock
 *         so account owners can cancel fraudulent recovery attempts.
 */
contract RecoveryModule {
    uint256 public constant MIN_TIMELOCK = 1 hours;
    uint256 public constant DEFAULT_TIMELOCK = 48 hours;

    struct AccountConfig {
        address owner;
        uint8 threshold;
        uint64 timelock;
        address[] guardians;
        mapping(address => bool) isGuardian;
    }

    struct RecoveryRequest {
        address proposedOwner;
        uint64 executeAfter;
        uint8 approvals;
        bool executed;
        bool cancelled;
        mapping(address => bool) approvedBy;
    }

    mapping(address => AccountConfig) private _configs;
    mapping(address => uint256) public nonceOf;
    mapping(address => mapping(uint256 => RecoveryRequest)) private _requests;

    error NotAccountOwner();
    error InvalidThreshold();
    error InvalidGuardian();
    error DuplicateGuardian();
    error NotGuardian();
    error RequestNotFound();
    error AlreadyApproved();
    error TimelockNotExpired(uint64 executeAfter);
    error InsufficientApprovals(uint8 current, uint8 required);
    error RequestClosed();
    error InvalidOwner();

    event RecoveryConfigured(address indexed account, uint8 threshold, uint64 timelock, address[] guardians);
    event RecoveryInitiated(address indexed account, uint256 indexed requestId, address proposedOwner, uint64 executeAfter);
    event RecoveryApproved(address indexed account, uint256 indexed requestId, address indexed guardian, uint8 approvals);
    event RecoveryExecuted(address indexed account, uint256 indexed requestId, address newOwner);
    event RecoveryCancelled(address indexed account, uint256 indexed requestId);

    /**
     * @notice Configure guardians, threshold, and time-lock for `msg.sender`'s account.
     */
    function configureRecovery(
        address[] calldata guardians,
        uint8 threshold,
        uint64 timelock
    ) external {
        if (guardians.length == 0 || threshold == 0 || threshold > guardians.length) {
            revert InvalidThreshold();
        }
        uint64 effectiveTimelock = timelock < MIN_TIMELOCK ? uint64(DEFAULT_TIMELOCK) : timelock;

        AccountConfig storage cfg = _configs[msg.sender];
        // Clear previous guardian flags
        for (uint256 i = 0; i < cfg.guardians.length; i++) {
            cfg.isGuardian[cfg.guardians[i]] = false;
        }
        delete cfg.guardians;

        cfg.owner = msg.sender;
        cfg.threshold = threshold;
        cfg.timelock = effectiveTimelock;

        for (uint256 i = 0; i < guardians.length; i++) {
            address g = guardians[i];
            if (g == address(0) || g == msg.sender) revert InvalidGuardian();
            if (cfg.isGuardian[g]) revert DuplicateGuardian();
            cfg.isGuardian[g] = true;
            cfg.guardians.push(g);
        }

        emit RecoveryConfigured(msg.sender, threshold, effectiveTimelock, guardians);
    }

    function initiateRecovery(address account, address proposedOwner) external returns (uint256 requestId) {
        AccountConfig storage cfg = _configs[account];
        if (!cfg.isGuardian[msg.sender]) revert NotGuardian();
        if (proposedOwner == address(0)) revert InvalidOwner();

        nonceOf[account] += 1;
        requestId = nonceOf[account];

        RecoveryRequest storage req = _requests[account][requestId];
        req.proposedOwner = proposedOwner;
        req.executeAfter = uint64(block.timestamp) + cfg.timelock;
        req.approvals = 1;
        req.approvedBy[msg.sender] = true;

        emit RecoveryInitiated(account, requestId, proposedOwner, req.executeAfter);
        emit RecoveryApproved(account, requestId, msg.sender, 1);
    }

    function approveRecovery(address account, uint256 requestId) external {
        AccountConfig storage cfg = _configs[account];
        if (!cfg.isGuardian[msg.sender]) revert NotGuardian();

        RecoveryRequest storage req = _requests[account][requestId];
        if (req.proposedOwner == address(0)) revert RequestNotFound();
        if (req.executed || req.cancelled) revert RequestClosed();
        if (req.approvedBy[msg.sender]) revert AlreadyApproved();

        req.approvedBy[msg.sender] = true;
        req.approvals += 1;

        emit RecoveryApproved(account, requestId, msg.sender, req.approvals);
    }

    function cancelRecovery(uint256 requestId) external {
        AccountConfig storage cfg = _configs[msg.sender];
        if (cfg.owner != msg.sender) revert NotAccountOwner();

        RecoveryRequest storage req = _requests[msg.sender][requestId];
        if (req.proposedOwner == address(0)) revert RequestNotFound();
        if (req.executed || req.cancelled) revert RequestClosed();

        req.cancelled = true;
        emit RecoveryCancelled(msg.sender, requestId);
    }

    function executeRecovery(address account, uint256 requestId) external {
        AccountConfig storage cfg = _configs[account];
        RecoveryRequest storage req = _requests[account][requestId];
        if (req.proposedOwner == address(0)) revert RequestNotFound();
        if (req.executed || req.cancelled) revert RequestClosed();
        if (req.approvals < cfg.threshold) revert InsufficientApprovals(req.approvals, cfg.threshold);
        if (block.timestamp < req.executeAfter) revert TimelockNotExpired(req.executeAfter);

        req.executed = true;
        cfg.owner = req.proposedOwner;

        emit RecoveryExecuted(account, requestId, req.proposedOwner);
    }

    function getRecoveryConfig(
        address account
    ) external view returns (address currentOwner, uint8 threshold, uint64 timelock, address[] memory guardians) {
        AccountConfig storage cfg = _configs[account];
        return (cfg.owner, cfg.threshold, cfg.timelock, cfg.guardians);
    }

    function getRequest(
        address account,
        uint256 requestId
    ) external view returns (address proposedOwner, uint64 executeAfter, uint8 approvals, bool executed, bool cancelled) {
        RecoveryRequest storage req = _requests[account][requestId];
        return (req.proposedOwner, req.executeAfter, req.approvals, req.executed, req.cancelled);
    }

    function isGuardianOf(address account, address candidate) external view returns (bool) {
        return _configs[account].isGuardian[candidate];
    }
}
