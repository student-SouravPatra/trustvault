// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {Ownable, Pausable, ReentrancyGuard} from "./SecurityBase.sol";

/**
 * @title TrustVaultAccount
 * @notice Minimal ERC-4337-compatible smart account supporting EntryPoint
 *         sponsored execution and authorized RecoveryModule ownership updates.
 */
contract TrustVaultAccount is ReentrancyGuard {
    address public owner;
    address public entryPoint;
    address public recoveryModule;
    uint256 public nonce;

    error Unauthorized();
    error InvalidAddress();
    error ExecutionFailed();

    event Executed(address indexed target, uint256 value, bytes data);
    event AccountOwnerUpdated(address indexed previousOwner, address indexed newOwner);

    constructor(address initialOwner, address _entryPoint, address _recoveryModule) {
        if (initialOwner == address(0)) revert InvalidAddress();
        owner = initialOwner;
        entryPoint = _entryPoint;
        recoveryModule = _recoveryModule;
    }

    modifier onlyOwnerOrEntryPoint() {
        if (msg.sender != owner && msg.sender != entryPoint) revert Unauthorized();
        _;
    }

    receive() external payable {}

    function execute(
        address target,
        uint256 value,
        bytes calldata data
    ) external onlyOwnerOrEntryPoint nonReentrant returns (bytes memory result) {
        nonce += 1;
        bool ok;
        (ok, result) = target.call{value: value}(data);
        if (!ok) revert ExecutionFailed();
        emit Executed(target, value, data);
    }

    function setOwnerFromRecovery(address newOwner) external {
        if (msg.sender != recoveryModule && msg.sender != owner) revert Unauthorized();
        if (newOwner == address(0)) revert InvalidAddress();
        address prev = owner;
        owner = newOwner;
        emit AccountOwnerUpdated(prev, newOwner);
    }
}

/**
 * @title TrustVaultPaymaster
 * @notice ERC-4337 gas-sponsorship paymaster with per-account daily quota caps
 *         and allowlisted target contracts so ordinary users never pay gas.
 */
contract TrustVaultPaymaster is Ownable, Pausable, ReentrancyGuard {
    uint256 public dailyCapPerAccount;
    mapping(address => bool) public allowlistedTargets;
    mapping(address => mapping(uint256 => uint256)) public dailySpent;

    error TargetNotAllowlisted(address target);
    error DailyQuotaExceeded(address account, uint256 requested, uint256 remaining);
    error InsufficientDeposit();
    error WithdrawFailed();

    event TargetAllowlisted(address indexed target, bool allowed);
    event GasSponsored(address indexed account, address indexed target, uint256 amount, uint256 day);
    event DailyCapUpdated(uint256 newCap);

    constructor(address initialOwner, uint256 _dailyCapPerAccount) Ownable(initialOwner) {
        dailyCapPerAccount = _dailyCapPerAccount;
    }

    receive() external payable {}

    function setAllowlistedTarget(address target, bool allowed) external onlyOwner {
        allowlistedTargets[target] = allowed;
        emit TargetAllowlisted(target, allowed);
    }

    function setDailyCap(uint256 newCap) external onlyOwner {
        dailyCapPerAccount = newCap;
        emit DailyCapUpdated(newCap);
    }

    /**
     * @notice Check whether a gasless user operation qualifies for sponsorship.
     */
    function canSponsor(
        address account,
        address target,
        uint256 estimatedGasCost
    ) public view returns (bool ok, uint256 remaining) {
        if (paused() || !allowlistedTargets[target]) return (false, 0);
        uint256 day = block.timestamp / 1 days;
        uint256 spent = dailySpent[account][day];
        if (spent >= dailyCapPerAccount) return (false, 0);
        remaining = dailyCapPerAccount - spent;
        return (estimatedGasCost <= remaining && address(this).balance >= estimatedGasCost, remaining);
    }

    /**
     * @notice Record sponsorship usage for an allowlisted target call.
     */
    function recordSponsorship(
        address account,
        address target,
        uint256 gasCost
    ) external onlyOwner whenNotPaused nonReentrant {
        if (!allowlistedTargets[target]) revert TargetNotAllowlisted(target);
        uint256 day = block.timestamp / 1 days;
        uint256 spent = dailySpent[account][day];
        if (spent + gasCost > dailyCapPerAccount) {
            revert DailyQuotaExceeded(account, gasCost, dailyCapPerAccount > spent ? dailyCapPerAccount - spent : 0);
        }
        if (address(this).balance < gasCost) revert InsufficientDeposit();
        dailySpent[account][day] = spent + gasCost;
        emit GasSponsored(account, target, gasCost, day);
    }

    function withdraw(address payable to, uint256 amount) external onlyOwner nonReentrant {
        if (address(this).balance < amount) revert InsufficientDeposit();
        (bool ok, ) = to.call{value: amount}("");
        if (!ok) revert WithdrawFailed();
    }
}
