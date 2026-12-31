# ADR-002: ERC-4337 Account Abstraction & Gasless Paymaster

- **Status**: Accepted
- **Date**: 2026-12-31

## Context
Traditional crypto wallets require seed phrases (lost phrase = lost life records) and native gas tokens, blocking adoption for ordinary users.

## Decision
Adopt `TrustVaultAccount` (ERC-4337-compatible smart account) paired with `TrustVaultPaymaster` (daily per-account quota + allowlisted targets) and `RecoveryModule` (M-of-N guardian recovery with 48-hour time-lock and owner cancellation window). Core registries are **immutable** with `Pausable` emergency stops instead of proxy upgradeability to minimize audit surface.

## Consequences
- Users never hold seed phrases or pay gas in Beginner/Intermediate modes.
- Pro mode retains encrypted self-custody key export.
- Paymaster budget must be funded and monitored before production mainnet launch.
