# ADR-005: Offline-First Sync & Optimistic Anchoring

- **Status**: Accepted
- **Date**: 2026-12-31

## Context
Target users operate on low-end Android phones with intermittent 2G/3G networks; blocking the UI on network or blockchain finality causes abandonment.

## Decision
Use a Service Worker (`apps/web/public/sw.js`) for shell caching plus **IndexedDB (`Dexie`)** (`apps/web/src/lib/db.ts`) to store offline records and queued sync mutations. Every save shows instant feedback (`Saved locally · Queued`), syncs idempotently via `client_record_id` to `POST /api/v1/sync/push`, and transitions to `Sealed on ledger` once the background Merkle batch confirms.

## Consequences
- Zero data loss on dropped connections.
- Duplicate retries resolve deterministically without creating duplicate documents.
- Server-wins conflict strategy keeps MVP predictable while flagging conflicts explicitly.
