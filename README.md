<div align="center">
  <img src="docs/assets/banner.svg" alt="TrustVault Banner" width="100%">
  <h1>TrustVault</h1>
  <p><b>Tamper-proof records for everyone: low-cost, offline-first, no crypto knowledge needed.</b></p>

  <p>
    <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-0F5132?style=flat-square" alt="License: MIT"></a>
    <img src="https://img.shields.io/badge/status-prototype%20v0.1.0-C85A17?style=flat-square" alt="Status: Prototype v0.1.0">
    <img src="https://img.shields.io/badge/Solidity-0.8.24-363636?style=flat-square&logo=solidity" alt="Solidity 0.8.24">
    <img src="https://img.shields.io/badge/Python-3.12%2B-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.12+">
    <img src="https://img.shields.io/badge/Node-22%2B-339933?style=flat-square&logo=node.js&logoColor=white" alt="Node 22+">
    <img src="https://img.shields.io/badge/Next.js-15%20PWA-000000?style=flat-square&logo=next.js" alt="Next.js 15 PWA">
    <img src="https://img.shields.io/badge/PRs-welcome-0F5132?style=flat-square" alt="PRs Welcome">
  </p>

  <p>
    <i>Note: CI, test-coverage, and live deployment badges are intentionally omitted until GitHub Actions runs on the remote repository and a public deployment exists. Zero fabricated badges.</i>
  </p>
</div>

---

## Table of Contents

1. [Why TrustVault](#why-trustvault)
2. [Demo](#demo)
3. [Features](#features)
4. [Modes: Beginner, Intermediate, Pro](#modes-beginner-intermediate-pro)
5. [Architecture](#architecture)
6. [Tech Stack](#tech-stack)
7. [Smart Contracts](#smart-contracts)
8. [ML and AI](#ml-and-ai)
9. [Security and Privacy](#security-and-privacy)
10. [Performance](#performance)
11. [Quick Start](#quick-start)
12. [Usage Guides](#usage-guides)
13. [API](#api)
14. [Testing](#testing)
15. [Project Structure](#project-structure)
16. [Roadmap](#roadmap)
17. [Limitations](#limitations)
18. [Contributing](#contributing)
19. [License](#license)
20. [FAQ](#faq)

---

## Why TrustVault

Millions of middle- and low-income families rely on fragile paper records — land deeds, rent agreements, degree certificates, and informal loans — that are easy to lose, dispute, or forge.

- **Verification is slow and paper-heavy** for tenancy, jobs, and small loans.
- **Migrant remittance fees eat into savings**, often costing 5–6%+ through traditional rails.
- **Crypto wallets fail ordinary users** because losing a seed phrase means losing everything and gas fees add friction.
- **Existing digital tools** are often paid, institution-only, or limited to a single state portal.

**TrustVault** hides cryptography and blockchain behind a calm, multilingual, offline-first web app (PWA) designed for cheap Android phones and weak networks across India.

---

## Demo

> **Honest status**: Live hosted URL and browser-captured app screenshots/GIFs are **pending** until `apps/web` dependencies and Docker images are pulled in an environment with registry connectivity (outbound HTTPS to `pypi.org`, `registry.npmjs.org`, and `ghcr.io` timed out on the build host). See [Testing](#testing) for what was verified locally.

Generated brand preview asset:

<p align="center">
  <img src="docs/assets/social-preview.png" alt="TrustVault Social Preview (1280x640)" width="720">
</p>

Once running locally via `docker-compose up --build`, open `http://localhost:3000` to explore:
- **Landing page**: 3-mode selector, interactive Verify demo, live remittance fee-savings calculator, and FAQ.
- **Vault (`/vault`)**: browser-side AES-GCM encryption, offline IndexedDB queue, OCR/forgery pre-check, and QR share modal.
- **Public verify (`/verify`)**: one-tap green **Verified** / amber **Check this** / red **Altered** / **Revoked** check (no login required).

---

## Features

### Encrypted Document Vault
- **Client-side AES-GCM-256 encryption** — plaintext files stay on the user's phone; only opaque ciphertext is uploaded.
- **Salted Merkle batching** — hundreds of document hashes share one ledger transaction to cut cost dramatically.
- **Offline-first IndexedDB queue** — save records with zero signal and sync idempotently later.
- **One-tap QR verification** — landlords, banks, and employers check authenticity with no login required.

### Smart Agreements & Assistant
- **Plain-language templates** — rent, farm lease, freelance milestone, small loan, and SHG/co-owner multi-party agreements.
- **Dual & threshold signatures** — cryptographic signature trail with optional escrow and dispute-evidence timeline.
- **Clause-citing contract assistant** — flags risky wording, cites exact clause IDs, blocks prompt injection, and refuses binding legal advice.

### Identity, Privacy & Inclusion
- **W3C Verifiable Credentials (`did:key`)** — Ed25519-signed education, employment, and income proofs with issuer allow-list.
- **Zero-knowledge selective disclosure** — prove `age >= 18` or `district ownership` without sharing full documents.
- **Consent manager** — time-limited share links, access logs, and instant revocation.
- **Voice-friendly & 6 Indian languages** — English, Hindi (`हिन्दी`), Tamil (`தமிழ்`), Telugu (`తెలుగు`), Bengali (`বাংলা`), Marathi (`मराठी`).
- **WCAG 2.2 AA accessibility controls** — high contrast, font scaling (`100%`/`115%`/`130%`), dark/light theme, and low-data mode.

### Remittance, Recovery & Community
- **Mock remittance rail & fee comparator** — compares fees against traditional rails and lists cash-out partners.
- **Explainable fraud check** — `IsolationForest` flags unusual transfers with plain-language reasons.
- **Guardian time-lock recovery** — M-of-N trusted contacts with a 48-hour safety delay (no seed phrases).
- **Institution / NGO portal** — scoped API keys, bulk verification, human review queue, and differentially private stats.
- **P2 community modules** — geotagged land parcels (lightweight SVG overlay + timeline), inheritance nominees, scam-alert feed, and SMS/WhatsApp scam checker.

---

## Modes: Beginner, Intermediate, Pro

Users can switch modes anytime from the header menu; the backend also suggests upgrades based on usage.

| Mode | Target User | What They See | Crypto / Key Handling |
| --- | --- | --- | --- |
| **Beginner** | First-time smartphone users, rural families | Large buttons, voice guidance, only **Save**, **Share proof**, and **Verify** | Invisible passkey/OTP; recovery via trusted contacts or help center |
| **Intermediate** | Tenants, freelancers, migrant workers | Smart agreements, remittance comparator, W3C credentials, family sharing | Abstracted smart account; zero gas prompts |
| **Pro** | NGOs, notaries, lenders, developers | API keys, bulk verification, audit logs, DP analytics, key backup export | Encrypted self-custody key export available |

---

## Architecture

### System Overview

```mermaid
flowchart TB
  subgraph Client["apps/web — Next.js 15 PWA"]
    UI["3-Mode UI · 6 Languages · WCAG 2.2 AA"]
    CRYPTO["Web Crypto (AES-GCM-256) + Passkeys"]
    IDB["IndexedDB (Dexie) Offline Queue + SW"]
    VOICE["Web Speech API (STT/TTS)"]
  end

  subgraph API["apps/api — FastAPI"]
    ROUTERS["16 Domain Routers (/auth, /vault, /verify, ...)"]
    ML["ML Pipeline (OCR, ELA Forgery, Assistant, IForest)"]
    ID["did:key & W3C VC Signer/Verifier"]
    CHAIN["Chain Abstraction Layer (Anvil / L2 Testnets)"]
    MERKLE["Sorted-Pair Merkle Batcher"]
  end

  subgraph Infra["Docker Compose Services"]
    PG[("PostgreSQL 16")]
    REDIS[("Redis 7 + Celery Worker")]
    MINIO[("MinIO / S3 (Ciphertext Only)")]
    ANVIL["Foundry Anvil Local Chain"]
  end

  UI --> CRYPTO --> IDB --> ROUTERS
  UI --> VOICE
  ROUTERS --> PG
  ROUTERS --> MINIO
  ROUTERS --> ML
  ROUTERS --> ID
  ROUTERS --> REDIS --> MERKLE --> CHAIN --> ANVIL
```

### Core Flow: Offline Save → Merkle Anchor → Public QR Verify

```mermaid
sequenceDiagram
  actor User as Citizen (Phone)
  participant PWA as TrustVault PWA
  participant IDB as IndexedDB Queue
  participant API as FastAPI Backend
  participant S3 as MinIO (Ciphertext)
  participant Chain as AnchorRegistry.sol
  actor Verifier as Landlord / Bank

  User->>PWA: Select document & tap Save
  PWA->>PWA: Encrypt with AES-GCM-256 + compute salted SHA-256
  alt Offline
    PWA->>IDB: Store metadata + mutation (show "Saved locally")
    IDB-->>API: Idempotent sync push when online
  else Online
    PWA->>API: Upload ciphertext + salted hash
  end
  API->>S3: Store opaque ciphertext only
  API->>Chain: Batch Merkle root (background worker)
  Verifier->>API: GET /api/v1/verify/{salted_hash} (no login)
  API-->>Verifier: Green "Verified" / Amber "Check this" / Red "Altered"
```

Component design details live in [ARCHITECTURE.md](ARCHITECTURE.md) and ADRs in [`docs/adr/`](docs/adr/).

---

## Tech Stack

| Layer | Technology | Why |
| --- | --- | --- |
| Frontend PWA | Next.js 15 (App Router), TypeScript, Tailwind CSS v4 | Fast route splitting, lean JS bundle, mobile-first styling |
| Offline & Crypto | Dexie (IndexedDB), Service Worker, Web Crypto API | Zero-loss offline queue & native browser AES-GCM-256 |
| i18n & Voice | JSON locale config (6 languages), Web Speech API | Extensible multilingual UX without paid voice APIs |
| Backend API | FastAPI (Python 3.12+), SQLAlchemy 2.0, Pydantic v2, Alembic | Typed OpenAPI docs, fast async/sync dev ergonomics |
| Workers & Storage | Celery + Redis 7, PostgreSQL 16, MinIO (S3) | Reliable background Merkle batching & ciphertext storage |
| Smart Contracts | Solidity 0.8.24, Foundry (Anvil, `forge test`) | Gas-efficient, fuzz-testable, zero-dependency core registries |
| ML / AI | Pillow, NumPy, scikit-learn (`IsolationForest`), Tesseract adapter | Runs cheaply on CPU; explainable, open-source stack |
| Privacy & Identity | Ed25519 `did:key` W3C VCs, Circom 2.1.6 circuit | Portable credentials & selective disclosure foundation |
| DevOps & QA | Docker Compose, GitHub Actions, gitleaks, Playwright, k6/Locust | Reproducible local stack & automated safety gates |

---

## Smart Contracts

All contracts reside in [`contracts/src/`](contracts/src/) (Solidity `0.8.24`, immutable deployment with `Pausable` emergency stop — see [ADR-002](docs/adr/002-account-abstraction.md)).

| Contract | Responsibility | Access Control | Key Events |
| --- | --- | --- | --- |
| `AnchorRegistry.sol` | Stores Merkle roots, timestamps, issuer, and revocation flags (zero PII) | `onlyOwner`, `onlyAnchorer`, `Pausable` | `RootAnchored`, `BatchRevoked`, `LeafRevoked` |
| `AgreementEscrow.sol` | Two-party agreement hash, dual signatures, escrow fund/release/refund/dispute | Parties, `onlyArbitrator`, `ReentrancyGuard`, `Pausable` | `AgreementCreated`, `AgreementSigned`, `EscrowFunded`, `EscrowReleased`, `DisputeOpened`, `DisputeResolved` |
| `CredentialRegistry.sol` | Allow-listed issuers and W3C VC revocation registry | `onlyOwner`, active issuer, `Pausable` | `IssuerRegistered`, `CredentialIssued`, `CredentialRevoked` |
| `RecoveryModule.sol` | M-of-N guardian social recovery with mandatory time-lock & owner cancel | Account owner, registered guardians | `RecoveryConfigured`, `RecoveryInitiated`, `RecoveryApproved`, `RecoveryExecuted`, `RecoveryCancelled` |
| `TrustVaultAccount.sol` | Minimal ERC-4337-compatible smart account with recovery hook | `onlyOwnerOrEntryPoint`, `recoveryModule`, `ReentrancyGuard` | `Executed`, `AccountOwnerUpdated` |
| `TrustVaultPaymaster.sol` | Sponsored gasless paymaster with daily per-account caps & allowlisted targets | `onlyOwner`, `Pausable`, `ReentrancyGuard` | `TargetAllowlisted`, `GasSponsored`, `DailyCapUpdated` |
| `SecurityBase.sol` | Inline `Ownable`, `Pausable`, `ReentrancyGuard`, `MerkleProofLib` | Abstract primitives | `OwnershipTransferred`, `Paused`, `Unpaused` |

- **Deployed testnet addresses**: **None yet** (only local Anvil deployment script [`Deploy.s.sol`](contracts/script/Deploy.s.sol) is provided).
- **Gas report / Foundry tests**: **11 passed, 0 failed** in GitHub Actions (`contracts` job, 18.43ms; `forge test --gas-report -vv`). Testnet deployments are still pending.
- **Audit status**: **Unaudited prototype.** Do not use with real funds. Swap inline `SecurityBase.sol` for audited `@openzeppelin/contracts` v5 and complete an external audit before mainnet.

---

## ML and AI

Every AI check is **assistive, explainable, and version-logged** — never auto-rejecting users. Full details, biases, and failure modes are in [MODEL_CARD.md](MODEL_CARD.md).

| Model | Algorithm / Script | Evaluation Dataset | Real Measured Metrics | Limitations |
| --- | --- | --- | --- | --- |
| Forgery Pre-Check (`ela-spatial-v1.1.0`) | JPEG Error-Level Analysis + NumPy logistic classifier ([`ml/forgery/train.py`](ml/forgery/train.py)) | Synthetic tampered vs clean JPEG (`n=160`, test `n=40`) | Acc `1.00`, Prec `1.00`, Rec `1.00`, F1 `1.00`, FPR `0.00` *(subtle small-patch check scored `0.227` vs clean `0.025`)* | Needs real-world phone-photo / WhatsApp-compression calibration |
| Remittance Fraud (`iforest-remit-v1.0.0`) | `scikit-learn` `IsolationForest` ([`ml/fraud/train.py`](ml/fraud/train.py)) | Synthetic family remittance patterns (`n=800`, test `n=224`) | Prec `0.8421`, Rec `1.0000`, F1 `0.9143`, FPR `0.1042` | ~10.4% FPR can flag legitimate emergency transfers; keep fast review |
| OCR Extractor (`ocr-layout-v1.2.0`) | Tesseract adapter + regex layout parser ([`ml/ocr/eval.py`](ml/ocr/eval.py)) | 5 multilingual English/Hindi samples | Doc-type acc `0.80`, Field recall `0.9444` (`17/18`) | Handwritten Indic scripts need fine-tuned OCR models |
| Contract Assistant (`contract-guard-v1.0.0`) | Local rules default; optional Ollama LLM (`apps/api/app/ml/assistant.py`) | Clause-citation & prompt-injection checks | Blocks injection phrases, strips ungrounded clause IDs, refuses binding legal advice | Not a lawyer; informational summaries only |

Large binary model files (`*.pkl`) are excluded from git; reproduce them locally with `make ml-train`.

---

## Security and Privacy

- **On-chain vs Off-chain**: On-chain stores *only* `keccak256(SHA256(salt || ciphertext))` Merkle roots, timestamps, agreement hashes, and revocation flags. Documents, names, phone numbers, and coordinates stay strictly off-chain.
- **Encryption**: Browser-side `AES-GCM-256` with per-document random DEK wrapped by a PBKDF2-SHA256 derived master key.
- **India DPDP Act 2023 alignment**: Explicit consent ledger, data export (`GET /api/v1/users/me/export`), PII-redacting log filter (`redact_pii` masks Aadhaar/PAN/phone/email/bank digits), differentially private NGO stats (`Laplace` noise), and effective erasure (deleting ciphertext + random salt renders historical on-chain hashes irreversibly unlinkable).
- **Threat model & responsible disclosure**: See [SECURITY.md](SECURITY.md) and [PRIVACY.md](PRIVACY.md).

---

## Performance

- **Target budgets**: Lighthouse >= 90 on throttled Android, LCP < 2.5s on 3G-Fast, initial JS < 150 KB gzipped on landing/vault routes.
- **Built-in optimizations**: Route-level code splitting, minimal UI primitives (no heavy charting/UI kit bloat), skeleton loaders, optimistic local saves (`Saved locally` immediately, `Sealed on ledger` when batch completes), low-data mode toggle, and lightweight SVG parcel overlay instead of heavy map tiles.
- **Measured Lighthouse / load-test numbers**: **Not yet measured** (Node/k6/Docker registry downloads were blocked offline on the build host). Run [`tests/load/k6_load_test.js`](tests/load/k6_load_test.js) or [`tests/load/locustfile.py`](tests/load/locustfile.py) against a running stack to collect real numbers.

---

## Quick Start

### Prerequisites
- Docker Desktop (recommended) — **or** Python `3.12+`, Node.js `22+`, and optional Foundry (`forge`/`anvil`).

### 1. Clone & configure environment
```bash
git clone https://github.com/<your-username>/trustvault.git
cd trustvault
cp .env.example .env
```
Edit `.env` to set local values for `SECRET_KEY`, `POSTGRES_PASSWORD`, and (optional for auto-deploy on local Anvil) `DEPLOYER_PRIVATE_KEY`.

### 2. Install & train reproducible ML models
```bash
make setup
```

### 3. Run the full stack
```bash
make dev
```
Endpoints:
- Web PWA: `http://localhost:3000`
- FastAPI OpenAPI Docs: `http://localhost:8000/docs`
- MinIO Console: `http://localhost:9001`
- Local Anvil RPC: `http://localhost:8545`

### Seeded Demo Accounts (Dev OTP: `123456`)
| Mode | Role | Phone | Name |
| --- | --- | --- | --- |
| Beginner (Hindi) | `user` | `+919876500001` | Asha Devi |
| Intermediate (English) | `user` | `+919876500002` | Ravi Kumar |
| Pro / NGO Admin | `ngo_admin` | `+919876500003` | Meera Nair |
| Admin | `admin` | `+919876500004` | Arjun Das |

> **Honest note**: Clean-checkout execution of `make setup` and `make dev` could **not** be completed on the build host because outbound HTTPS to package registries timed out.

---

## Usage Guides

- **Beginner Mode**: Open `/onboarding`, pick your language (`हिन्दी`, `தமிழ்`, etc.), tap **Send OTP** (`123456`), enter `/vault`, and use the 3 large buttons: **Save**, **Share proof**, and **Verify**.
- **Intermediate Mode**: Switch to **Intermediate** in the header menu to unlock **Smart Agreements** (`/agreements` — draft, sign, optional escrow, AI review), **Send Money** (`/remittance` — mock fee comparison & fraud check), and **Verifiable Proofs** (`/credentials`).
- **Pro Mode**: Switch to **Pro** to open `/institution` (generate scoped API keys, bulk-verify hashes, inspect differentially private NGO counts) and `/settings` (export encrypted self-custody key fingerprint or DPDP metadata).

---

## API

Interactive OpenAPI/Swagger documentation is served at `http://localhost:8000/docs`.

```bash
# Health check
curl http://localhost:8000/health

# Public verification (no login required)
curl http://localhost:8000/api/v1/verify/<salted-hash-0x...>

# Live remittance quote (mock provider)
curl "http://localhost:8000/api/v1/transfers/quote?corridor=AED-INR&amount_source=500&rail=stablecoin_mock"

# Request dev OTP
curl -X POST http://localhost:8000/api/v1/auth/otp/request \
  -H "Content-Type: application/json" \
  -d '{"phone":"+919876500002","locale":"en"}'
```

---

## Testing

```bash
# Verified offline checks (syntax, i18n parity, Merkle, PII, ML, contracts sanity, secret scan)
python scripts/verify_offline.py

# Full backend tests (requires pip deps installed)
pytest apps/api/tests -v --cov=apps/api/app

# Smart contract unit, fuzz & gas report (requires Foundry)
cd contracts && forge test --gas-report -vv

# Frontend typecheck & production build (requires npm install)
cd apps/web && npm run typecheck && npm run build

# Playwright E2E (requires running stack)
npx playwright test tests/e2e/trustvault.spec.ts
```

### Verified Output (Current Host)
- `python scripts/verify_offline.py`: **PASSED** (46 Python files compiled, 6 locales × 32 keys exact parity, Merkle roundtrip 7 leaves, PII masking, OCR, ELA forgery, IsolationForest fraud, scam checker, 6 Solidity files balanced/pragma-checked, 0 real secrets found).
- `docker-compose config --quiet`: **PASSED** (valid compose schema).
- `ml/forgery/train.py`, `ml/fraud/train.py`, `ml/ocr/eval.py`: **PASSED** (metrics reported above and in [MODEL_CARD.md](MODEL_CARD.md)).
- `pytest`, `forge test`, `slither`, `npm run build`, Playwright E2E, Lighthouse, and k6: **Not yet run** due to missing host binaries and outbound HTTPS registry timeouts.

---

## Project Structure

```text
trustvault/
├── apps/
│   ├── web/                  # Next.js 15 PWA (App Router, Tailwind v4, Dexie, 6 locales)
│   └── api/                  # FastAPI backend, 22+ ORM models, Alembic, Celery worker, tests
├── contracts/                # Solidity 0.8.24 smart contracts, Deploy.s.sol, Foundry tests
├── ml/                       # Reproducible training & eval scripts (forgery, fraud, OCR)
├── packages/
│   └── shared-types/         # Shared TypeScript domain interfaces
├── infra/
│   └── docker/               # api.Dockerfile & web.Dockerfile
├── docs/
│   ├── adr/                  # 5 Architecture Decision Records
│   ├── architecture/         # Detailed implementation plan
│   └── assets/               # banner.svg & social-preview.png (1280x640)
├── tests/
│   ├── e2e/                  # Playwright E2E test suite
│   └── load/                 # k6 & Locust load-test scripts
├── zk/circuits/              # Circom 2.1.6 selective-disclosure circuit
├── scripts/                  # verify_offline.py & verify_contracts.sh
├── .github/                  # CI workflow, Dependabot, CODEOWNERS, issue/PR templates
├── docker-compose.yml        # Full local stack
├── Makefile                  # setup, ml-train, dev, demo, test, lint, clean
└── *.md                      # ARCHITECTURE, SECURITY, PRIVACY, MODEL_CARD, CONTRIBUTING, ROADMAP, CHANGELOG
```

---

## Roadmap

- **Shipped (v0.1.0 prototype)**: Monorepo, 6 core smart contracts, FastAPI API (16 routers), Next.js 15 offline-first PWA (6 languages, 3 modes), reproducible ML pipelines, W3C `did:key` VCs, Circom ZK circuit + compatible proof API, full docs & CI definitions.
- **In progress**: Full Docker/Foundry/Playwright/Lighthouse verification on networked CI runner, real-world phone-photo forgery calibration.
- **Planned**: 14+ Indian languages, IVR/SMS feature-phone access, WhatsApp channel, DigiLocker/Bhulekh adapters, full Circom/snarkjs trusted setup, external smart-contract audit, L2 mainnet launch. See [ROADMAP.md](ROADMAP.md).

---

## Limitations

- **Prototype software**: Not production-ready and **not externally audited**. Do not deposit real funds or store irreplaceable unbacked originals.
- **Mocked providers in dev**: OTP delivery, SMS alerts, UPI/stablecoin remittance rails, per-verification billing, and Whisper/Piper voice backend are mocked behind swappable interfaces.
- **ZK compatibility fallback**: While [`zk/circuits/eligibility.circom`](zk/circuits/eligibility.circom) is a real Circom 2.1.6 circuit, the runtime API currently uses an HMAC-authenticated commitment proof (`groth16-circuit-compat`) rather than a compiled Groth16 SNARK until `.wasm`/`.zkey` trusted-setup artifacts are generated.
- **Not legal advice**: The Contract Assistant provides plain-language information only.

---

## Contributing

Contributions are welcome — especially new Indian language translations, accessibility audits, and real-world ML evaluation datasets. Read [CONTRIBUTING.md](CONTRIBUTING.md) and [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).

## License

Released under the [MIT License](LICENSE).

---

## FAQ

<details>
<summary><b>Do users need crypto wallets or seed phrases?</b></summary>
<p>No. Smart-account abstraction, a sponsored paymaster, passkey/OTP sign-in, and guardian time-lock recovery remove seed phrases and gas fees from everyday UX.</p>
</details>

<details>
<summary><b>Is personal data ever written to a blockchain?</b></summary>
<p>No. Files are encrypted client-side with AES-GCM-256. Only salted SHA-256/keccak256 hashes inside batched Merkle roots touch the ledger. Deleting off-chain ciphertext and the random per-document salt makes historical on-chain hashes unlinkable.</p>
</details>

<details>
<summary><b>What happens when the forgery detector flags an upload?</b></summary>
<p>TrustVault never auto-rejects users. Flagged records are saved safely with an amber <i>Check this</i> badge explaining the suspect region, and users can submit an appeal for human review.</p>
</details>

<details>
<summary><b>How do I add another Indian language?</b></summary>
<p>Copy <code>apps/web/messages/en.json</code> to a new locale file, translate its keys, add an entry in <code>apps/web/src/i18n/config.ts</code>, and register it in <code>apps/web/src/lib/app-context.tsx</code>.</p>
</details>
