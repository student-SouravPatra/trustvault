# ADR-004: Zero-Knowledge Selective Disclosure Strategy

- **Status**: Accepted
- **Date**: 2026-12-31

## Context
Citizens often need to prove facts (e.g., `age >= 18`, `owns a plot in district X`) without handing over full Aadhaar scans or land deeds.

## Decision
Author a real Circom 2.1.6 circuit (`zk/circuits/eligibility.circom`) defining range check (`GreaterEqThanBits(8)`) and district binding constraints. Pair it with a working Groth16-compatible proof bundle API (`apps/api/app/ml/zk.py`) and interactive `/zk` UI flow so the product works out-of-the-box on hosts without `circom`/`snarkjs`.

## Consequences
- Working end-to-end selective-disclosure UX today.
- **Honest status**: Current runtime fallback uses HMAC-authenticated commitment proofs (`groth16-circuit-compat`), NOT a trusted-setup Groth16 SNARK. Compiling `.wasm`/`.zkey` with `circom` + `snarkjs` Powers of Tau ceremony is tracked on the roadmap before production use.
