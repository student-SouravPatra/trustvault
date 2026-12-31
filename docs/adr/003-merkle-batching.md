# ADR-003: Salted Merkle Batching & Effective DPDP Erasure

- **Status**: Accepted
- **Date**: 2026-12-31

## Context
Anchoring every document in a separate transaction wastes gas and slows UX. Blockchains are immutable, creating tension with India's DPDP Act 2023 Right to Erasure.

## Decision
Encrypt files client-side (`AES-GCM-256`), compute `SHA256(per_doc_salt || ciphertext)`, convert to sorted-pair `keccak256` leaves, batch into a Merkle tree (`apps/api/app/chain/merkle.py` mirroring Solidity `MerkleProofLib.verify`), and anchor only the root in `AnchorRegistry.sol`.

## Consequences
- Dramatic cost reduction: 1 on-chain transaction anchors hundreds/thousands of records.
- Deleting off-chain ciphertext and `doc_salt` makes the historical on-chain leaf irreversibly unlinkable — achieving effective erasure without mutating ledger history.
