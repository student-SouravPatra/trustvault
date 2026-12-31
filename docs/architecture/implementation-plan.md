# TrustVault — Implementation Plan

> Tamper-proof, low-cost, offline-first, voice-friendly Progressive Web App (PWA) for verifiable identity, property papers, credentials, and everyday agreements in India. Blockchain is fully abstracted behind plain-language UX.

---

## 1. Mission & Design Principles

- **Zero crypto jargon** in Beginner mode: only **Save**, **Share proof**, **Verify**.
- **Offline-first & low-data**: IndexedDB (Dexie) local vault + background sync queue + text/audio low-data mode.
- **Privacy by design (India DPDP Act 2023)**: client-side AES-GCM-256 encryption before upload; only salted ciphertext hashes anchored via Merkle roots on-chain; off-chain ciphertext deletion delivers effective erasure.
- **Free & open-source core**: no paid runtime dependency; all external providers (OTP, LLM, RPC, SMS, UPI/stablecoin rails, S3) sit behind swappable interfaces with working local mocks.
- **Human-in-the-loop AI**: forgery & fraud checks explain their findings in plain language and route suspicious items to human review — never auto-rejecting a user.

---

## 2. High-Level Architecture

```mermaid
flowchart TB
  subgraph Client["Browser / Low-End Android PWA (Next.js 15)"]
    UI["3-Mode UI (Beginner / Intermediate / Pro)<br/>6 Languages (next-intl) + WCAG 2.2 AA"]
    CRYPTO["Client Crypto (Web Crypto AES-GCM-256)<br/>Passkey / WebAuthn + Self-Custody Export"]
    IDB["IndexedDB (Dexie)<br/>Offline Vault & Sync Queue"]
    SW["Service Worker (Workbox)<br/>Offline Shell & Background Sync"]
    ZK["Lazy-loaded ZK Module (snarkjs Groth16)"]
    VOICE["Voice Engine (Web Speech API + Whisper/Piper Adapter)"]
  end

  subgraph API["FastAPI Backend (Python 3.13)"]
    AUTH["Auth (JWT + Refresh, OTP, Passkeys, RBAC)"]
    VAULT["Vault / Anchor / Verify / Sync"]
    AGREE["Agreements / Escrow / Credentials / Consents"]
    TRANS["Remittance (Mock Rail) / Institutions / Admin"]
    MLAPI["ML Pipeline (OCR, ELA+CNN Forgery, Contract Assistant, Fraud IF)"]
    CHAIN["Chain Abstraction Layer (local / amoy / base_sepolia / arb_sepolia)"]
    ID["DID & W3C Verifiable Credentials (did:key Ed25519)"]
  end

  subgraph Infra["Docker Compose Services"]
    PG["PostgreSQL 16"]
    REDIS["Redis 7"]
    CELERY["Celery Worker (Merkle Batching, Async ML, Notifications)"]
    MINIO["MinIO (S3-Compatible Ciphertext Storage)"]
    ANVIL["Foundry Anvil Local Chain (ERC-4337 + Core Contracts)"]
  end

  UI --> CRYPTO --> IDB --> SW
  UI --> ZK
  UI --> VOICE
  SW --> API
  API --> PG
  API --> REDIS
  API --> MINIO
  REDIS --> CELERY
  CELERY --> CHAIN
  CHAIN --> ANVIL
```

---

## 3. Repository Structure

```text
trustvault/
├── frontend/                  # Next.js 15 App Router + TS + Tailwind v4 + PWA
│   ├── messages/              # en, hi, ta, te, bn, mr i18n JSON bundles
│   ├── public/                # manifest.webmanifest, sw.js, icons/
│   └── src/
│       ├── app/               # Landing, Auth, Vault, Verify, Agreements, Credentials,
│       │                      # Remittance, Recovery, ZK, Institution, NGO, Land, Scam, Settings, Admin
│       ├── components/        # Accessible UI primitives, mode shell, voice button, badges, charts
│       ├── i18n/              # Extensible language config
│       └── lib/               # crypto.ts, db.ts (Dexie), sync.ts, api.ts, zk.ts, voice.ts, chain/
├── backend/                   # FastAPI + SQLAlchemy 2.0 + Alembic + Celery
│   ├── alembic/               # Database migrations
│   ├── app/
│   │   ├── api/               # Routers: auth, users, vault, anchor, verify, agreements,
│   │   │                      # credentials, transfers, consents, institutions, admin, sync,
│   │   │                      # ml, zk, voice, community
│   │   ├── core/              # config, security, pii_redaction, rate_limit, logging, otel
│   │   ├── models/            # 22+ SQLAlchemy ORM models
│   │   ├── schemas/           # Pydantic v2 request/response schemas
│   │   ├── services/          # Business logic, idempotency, audit, notifications
│   │   ├── chain/             # Merkle tree + ChainAdapter (Anvil / L2 testnets)
│   │   ├── identity/          # did:key + W3C Verifiable Credentials signer/verifier
│   │   ├── storage/           # StorageAdapter (MinIO / S3 / local ciphertext fallback)
│   │   ├── ml/                # OCR, ELA+CNN forgery, contract assistant, IsolationForest fraud
│   │   └── workers/           # Celery tasks (Merkle batch anchor, async analysis, alerts)
│   └── tests/                 # Pytest unit & API integration tests
├── contracts/                 # Solidity 0.8.24 + Foundry
│   ├── src/                   # AnchorRegistry, AgreementEscrow, CredentialRegistry,
│   │                          # RecoveryModule, TrustVaultAccount, TrustVaultPaymaster
│   ├── test/                  # Unit, fuzz, and invariant tests
│   └── script/                # Deploy.s.sol (local & testnet) + deployed addresses JSON
├── ml/                        # Offline training/eval scripts & model artifacts
│   ├── forgery/               # Synthetic dataset generator, ELA+CNN train.py & eval.py
│   ├── fraud/                 # Remittance IsolationForest train.py & eval.py
│   └── ocr/                   # Multilingual layout extractor & evaluation benchmarks
├── zk/                        # Zero-knowledge proof circuit (age >= 18 & district proof)
│   ├── circuits/              # Circom circuit + witness/proof helpers
│   └── build/                 # Verification key & proof generator scripts
├── tests/
│   ├── e2e/                   # Playwright E2E flows
│   └── load/                  # k6 & Locust load-test scripts
├── docs/screenshots/          # Real verification screenshots
├── scripts/                   # Seed, contract deploy, Slither check, health check
├── .github/workflows/ci.yml   # Lint, typecheck, unit, contract, build, e2e CI
├── docker-compose.yml         # Full local stack
└── *.md                       # README, ARCHITECTURE, SECURITY, PRIVACY, MODEL_CARD,
                               # DECISIONS, CONTRIBUTING, ROADMAP, PHASE_REPORT
```

---

## 4. Feature Priority Matrix

### P0 (Core MVP)
- Onboarding: language selector (6 Indian languages), voice setup, phone-OTP / passkey login, DPDP consent ledger.
- Encrypted document vault with client-side AES-GCM-256 encryption; Merkle batching & on-chain root anchoring.
- OCR auto-fill & explainable ELA/CNN forgery pre-check (always human-reviewable).
- One-tap public QR verification (`/verify/[hash]`) — authentic / altered / revoked status, no login required.
- ERC-4337 smart-account abstraction + gasless paymaster + guardian/trusted-contact recovery.
- Smart agreements: templates (rent, farm lease, freelance, small loan), dual e-signature, optional escrow, dispute evidence timeline, clause-citing AI assistant.
- Offline-first installable PWA + low-data mode.
- WCAG 2.2 AA accessibility: screen-reader labels, high-contrast mode, adjustable font size, light/dark themes.

### P1 (Ecosystem & Privacy)
- Remittance rail (swappable mock UPI/stablecoin providers), cash-out partner directory, live fee comparison vs traditional rails, explainable IsolationForest fraud checks.
- W3C Verifiable Credentials (`did:key`) for education, employment, income + issuer registry (banks, colleges, employers).
- Zero-Knowledge selective disclosure flow (prove `age >= 18` or `district ownership` without disclosing document details).
- Consent manager: access history, time-limited share links, instant revocation.
- Institution portal: bulk verification API, API keys, usage & mock billing.
- Notary/NGO/cooperative assisted onboarding dashboard.
- Notifications: Web Push + mock SMS fallback.

### P2 (Community & Future-Ready)
- Land-parcel proof module with geotag, OpenStreetMap/Leaflet-free lightweight coordinate map overlay, ownership-history timeline.
- Multi-party agreements (co-owners / SHGs / cooperatives) with threshold signatures.
- Community scam-alert feed & suspicious message/document checker.
- Inheritance / nominee access release after verified conditions.
- Differentially private NGO analytics (Laplace noise added to aggregated counts).

---

## 5. Data Model Summary (PostgreSQL)

Core 22 tables + supporting tables (all with UUID PKs, foreign keys, created/updated timestamps, strategic indexes):
1. `users` — account, role (`user`, `family_member`, `notary`, `issuer`, `verifier`, `ngo_admin`, `admin`), mode (`beginner`, `intermediate`, `pro`), language, smart_account_address, status.
2. `devices` — registered client devices, push endpoints, low-data preference.
3. `passkeys` — WebAuthn credential ID, public key, counter, transports.
4. `profiles` — display name, preferred region, accessibility prefs, encrypted key backup envelope.
5. `documents` — metadata ONLY (salted hash, ciphertext object key, MIME, category, extracted_summary_enc, forgery_score, forgery_flags, review_status, model_version, owner_id).
6. `anchors` — document_id, salted_hash, merkle_batch_id, leaf_index, merkle_proof_json, status (`queued`, `batched`, `anchored`, `revoked`).
7. `merkle_batches` — merkle_root, leaf_count, chain_id, tx_hash, block_number, contract_address, status.
8. `proofs` — ZK proof records, proof_type, public_signals_json, verification_status, expires_at.
9. `credentials` — W3C VC JSON, vc_hash, issuer_id, holder_id, credential_type, status (`active`, `revoked`).
10. `issuers` — institution/college/bank/employer DID, name, category, verified_on_chain, allowlisted.
11. `verifiers` — verifier organization, DID, trust tier.
12. `agreements` — template_type, title, body_clauses_json, content_hash, creator_id, counterparty_id, parties_json, threshold, status (`draft`, `pending_signature`, `active`, `disputed`, `completed`, `cancelled`).
13. `signatures` — agreement_id, signer_id, signer_address, signature_hex, signed_hash, signed_at.
14. `escrows` — agreement_id, amount_inr, token_amount, chain_tx_hash, state (`none`, `funded`, `released`, `refunded`, `disputed`, `resolved`), arbitrator_id.
15. `transfers` — remittance sender/recipient, rail, amount_inr, fee_inr, fx_rate, traditional_fee_inr, fraud_score, fraud_reasons_json, status, payout_partner.
16. `guardians` — user_id, guardian_contact/user_id, label, status (`pending`, `active`, `removed`), recovery_requests.
17. `consents` — user_id, purpose (`vault_storage`, `ocr_processing`, `vc_sharing`, `dpdp_terms`), granted, scope, target_id, share_token, expires_at, revoked_at.
18. `access_logs` — actor_id, resource_type, resource_id, action, ip_hash, user_agent_hash, created_at.
19. `institutions` — organization details, kyc_status, billing_plan (mock), verification_quota.
20. `api_keys` — institution_id, key_prefix, key_hash, scopes, last_used_at, revoked_at.
21. `notifications` — user_id, channel (`web_push`, `sms_mock`, `in_app`), title, body, status, read_at.
22. `audit_logs` — immutable append-only security/admin event trail with actor, action, entity, diff summary, model_version.

Supporting tables: `refresh_tokens`, `otp_codes`, `land_parcels`, `scam_alerts`, `nominees`, `recovery_requests`, `dispute_events`, `appeals`.

---

## 6. Smart Contracts (`contracts/src/`)

| Contract | Responsibility | Security Controls |
| --- | --- | --- |
| `AnchorRegistry.sol` | Anchors Merkle roots with issuer, timestamp, revocation status, and batch ID. | `Ownable`/`AccessControl`, `Pausable`, events, NatSpec, zero PII. |
| `AgreementEscrow.sol` | Two-party agreement hash, dual signatures, escrow funding/release/refund/dispute/arbitration. | `ReentrancyGuard`, `Pausable`, explicit state machine, NatSpec. |
| `CredentialRegistry.sol` | Issuer allow-list + credential hash issuance/revocation registry. | `AccessControl` (ADMIN / ISSUER), `Pausable`, NatSpec. |
| `RecoveryModule.sol` | Guardian M-of-N recovery with configurable time-lock & owner cancel window. | Time-lock invariant, threshold bounds, duplicate guardian prevention. |
| `TrustVaultAccount.sol` | Lightweight ERC-4337 smart account with owner/recovery module execution hook. | Signature & EntryPoint checks, `ReentrancyGuard`. |
| `TrustVaultPaymaster.sol` | Gas-sponsoring paymaster interface with daily per-account quota caps. | Owner budget controls, allowlisted targets, `Pausable`. |

**Upgradeability Decision**: Core registry contracts are **immutable** (not proxy-upgraded) to maximize user trust and reduce upgrade-key risk. Future versions deploy alongside a version pointer, while `Pausable` handles emergencies. Recorded in `DECISIONS.md`.

---

## 7. API Surface (`/api/v1`)

| Prefix | Endpoints |
| --- | --- |
| `/auth` | `POST /otp/request`, `POST /otp/verify`, `POST /passkey/register/options`, `POST /passkey/register/verify`, `POST /passkey/login/options`, `POST /passkey/login/verify`, `POST /refresh`, `POST /logout` |
| `/users` | `GET /me`, `PATCH /me`, `PATCH /me/mode`, `GET /me/export`, `DELETE /me`, `GET/POST/DELETE /guardians`, `POST /recovery/initiate`, `POST /recovery/{id}/approve`, `POST /recovery/{id}/cancel` |
| `/vault` | `GET /documents`, `POST /documents`, `GET /documents/{id}`, `GET /documents/{id}/ciphertext`, `DELETE /documents/{id}`, `POST /documents/{id}/appeal` |
| `/anchor` | `POST /batch`, `GET /batches`, `GET /batches/{id}`, `GET /proof/{document_id}` |
| `/verify` | **Public**: `GET /{salted_hash}`, `POST /proof`, `POST /credential`, `GET /qr/{salted_hash}` |
| `/agreements` | `GET /templates`, `GET /`, `POST /`, `GET /{id}`, `POST /{id}/sign`, `POST /{id}/escrow/fund`, `POST /{id}/escrow/release`, `POST /{id}/escrow/dispute`, `POST /{id}/escrow/resolve`, `GET /{id}/timeline` |
| `/credentials` | `GET /issuers`, `POST /issuers`, `GET /`, `POST /issue`, `POST /{id}/revoke`, `POST /verify` |
| `/transfers` | `GET /quote`, `GET /partners`, `GET /`, `POST /`, `GET /{id}` |
| `/consents` | `GET /`, `POST /`, `POST /share`, `DELETE /{id}`, `GET /access-logs` |
| `/institutions` | `GET /profile`, `POST /api-keys`, `GET /api-keys`, `DELETE /api-keys/{id}`, `POST /bulk-verify`, `GET /usage` |
| `/admin` | `GET /metrics`, `GET /audit-logs`, `GET /reviews`, `POST /reviews/{doc_id}/resolve`, `POST /issuers/{id}/allowlist`, `GET /ngo/overview`, `GET /ngo/dp-stats` |
| `/sync` | `POST /push`, `GET /pull` |
| `/ml` | `POST /ocr`, `POST /forgery-check`, `POST /assistant/explain`, `POST /assistant/draft`, `POST /scam-check` |
| `/zk` | `GET /circuit`, `POST /verify`, `GET /proofs`, `POST /proofs` |
| `/voice` | `POST /stt`, `POST /tts` |
| `/community` | `GET/POST /land-parcels`, `GET/POST /scam-alerts`, `GET/POST/DELETE /nominees`, `GET /notifications`, `POST /notifications/{id}/read` |

---

## 8. Threat Model Summary (STRIDE)

| Threat | Mitigation |
| --- | --- |
| Spoofing (account takeover) | WebAuthn passkeys + hashed OTP with rate limits & TTL + rotating refresh tokens + guardian time-lock recovery. |
| Tampering (documents / DB) | Client-side AES-GCM auth tag + SHA-256 salted hash + Merkle root anchored on-chain + Solidity access control. |
| Repudiation (agreements) | Dual cryptographic signatures + append-only `audit_logs` + on-chain anchor timestamps + dispute timeline. |
| Information Disclosure | Zero PII on-chain; client-side encryption before upload; PII log redaction; ZK selective disclosure; DPDP export/delete. |
| Denial of Service | Rate limiting, pagination, upload size caps, paymaster per-user quotas, circuit breakers, offline resilience. |
| Elevation of Privilege | Strict server-side RBAC dependencies, Pydantic validation, scoped API keys (hashed), non-custodial key separation. |
| Prompt Injection / Hallucination | Delimited user clause inputs, injection pattern sanitizer, strict clause-citation verifier, legal-advice refusal guard. |

---

## 9. Phased Milestones & Verification

| Phase | Scope | Verification Gate |
| --- | --- | --- |
| **Phase 0** | Repo structure, design system, i18n (6 langs), PWA shell, Docker Compose (pg, redis, minio, anvil), CI | Compose config valid, frontend builds, shell renders |
| **Phase 1** | Auth (OTP + Passkey + JWT refresh), onboarding, DPDP consent, smart account & paymaster | Auth unit/API tests, onboarding screenshot |
| **Phase 2** | Client AES-GCM vault, IndexedDB offline queue, Merkle batching, AnchorRegistry, QR verify | Merkle + contract tests, offline->sync flow, verify QR screenshot |
| **Phase 3** | OCR field extractor, ELA+CNN forgery detector (train/eval + model card), human review queue | ML eval metrics JSON, unit tests, upload forensics screenshot |
| **Phase 4** | Smart agreements, AgreementEscrow, e-signatures, dispute timeline, clause-citing contract assistant | Contract + API tests, assistant prompt-injection test, screenshot |
| **Phase 5** | `did:key` W3C VCs, CredentialRegistry, real ZK selective disclosure proof, institution portal | VC + ZK proof tests, portal screenshot |
| **Phase 6** | Remittance mock rail + fee calculator, IsolationForest fraud model, RecoveryModule, Notary/NGO dashboard, P2 features | Fraud eval metrics, recovery time-lock tests, dashboard screenshots |
| **Phase 7** | A11y WCAG 2.2 AA audit, performance/bundle optimization, security review, k6/Locust load test, Playwright E2E, full docs | Test suite report, gas report, Lighthouse/perf check, final docs |

---

## 10. Risks & Mitigations

- **Toolchain availability on Windows host**: `forge`/`slither`/`tesseract`/`circom` are not installed natively on the host. *Mitigation*: Run Foundry (`ghcr.io/foundry-rs/foundry`) via Docker Desktop (which IS running locally) and provide Python-native ELA/CNN/IsolationForest/OCR adapters + deterministic ZK proof harness compatible with `snarkjs`/Circom artifacts.
- **Low-end phone bundle budget (<150 KB gzipped initial JS)**: *Mitigation*: Route-level code splitting, dynamic imports for ZK/charts/camera/scanner, server components on landing route, minimal UI primitives without heavy bloat.
- **External paid/live dependencies**: *Mitigation*: Every external service (SMS/OTP, UPI/stablecoin, LLM, L2 RPC) has a clean interface and zero-cost local mock implementation.
- **On-chain immutability vs DPDP Right to Erasure**: *Mitigation*: Anchor only `SHA256(salt || ciphertext)`; deleting the encrypted blob and salt in off-chain storage renders the on-chain hash irreversibly unlinkable.
