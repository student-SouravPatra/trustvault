# ADR-001: Chain Choice & Network Abstraction

- **Status**: Accepted
- **Date**: 2026-12-31

## Context
Middle- and low-income citizens cannot afford Ethereum L1 gas fees or vendor lock-in to a single network.

## Decision
Deploy Solidity `0.8.24` contracts behind a chain abstraction layer (`apps/api/app/chain/adapter.py` and `apps/web/src/lib/chain/adapter.ts`) supporting:
1. Local Foundry **Anvil** (`31337`) for zero-cost development and CI.
2. Low-fee EVM L2 testnets (**Polygon Amoy**, **Base Sepolia**, **Arbitrum Sepolia**) selectable via `ACTIVE_CHAIN`.

## Consequences
- Zero code changes to switch L2s.
- Low per-batch anchoring cost (fractions of a rupee when batched).
- Testnet/mainnet deployment requires explicit RPC credentials and external audit first.
