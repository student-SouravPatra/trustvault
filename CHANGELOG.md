# Changelog

All notable changes to TrustVault follow [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and [Semantic Versioning](https://semver.org/).

## [0.1.0] - 2026-12-31

### Added
- **Monorepo Layout**: `/apps/web`, `/apps/api`, `/contracts`, `/ml`, `/packages/shared-types`, `/infra/docker`, `/docs/{adr,architecture,assets}`, `/tests/{e2e,load}`, `/zk`, `/scripts`.
- **Smart Contracts (`contracts/`)**: `AnchorRegistry`, `AgreementEscrow`, `CredentialRegistry`, `RecoveryModule`, `TrustVaultAccount`, `TrustVaultPaymaster`, `SecurityBase`, `Deploy.s.sol`, and Foundry unit/fuzz tests (`TrustVault.t.sol`).
- **API (`apps/api/`)**: FastAPI backend with 16 routers (`/auth`, `/users`, `/vault`, `/anchor`, `/verify`, `/agreements`, `/credentials`, `/transfers`, `/consents`, `/institutions`, `/admin`, `/sync`, `/ml`, `/zk`, `/voice`, `/community`), 22+ SQLAlchemy models, Alembic config, Celery worker, PII-redacting logging, rate limiting, security headers, and idempotent seed script.
- **Web PWA (`apps/web/`)**: Next.js 15 App Router, Tailwind CSS v4, offline-first Dexie IndexedDB queue, Service Worker, client-side AES-GCM-256 Web Crypto, Web Speech API voice helper, 6 Indian languages (`en`, `hi`, `ta`, `te`, `bn`, `mr`), 3 modes (Beginner / Intermediate / Pro), and WCAG 2.2 AA accessibility controls.
- **ML & Privacy (`ml/`, `zk/`)**: ELA forgery pre-check (`ela-spatial-v1.1.0`), IsolationForest fraud detector (`iforest-remit-v1.0.0`), multilingual OCR layout extractor (`ocr-layout-v1.2.0`), clause-citing contract assistant with prompt-injection defense, scam checker, `did:key` W3C VCs, and `eligibility.circom` ZK circuit + compatible proof flow.
- **Docs, CI & Governance**: `README.md`, `ARCHITECTURE.md`, `SECURITY.md`, `PRIVACY.md`, `MODEL_CARD.md`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `ROADMAP.md`, 5 ADRs, SVG banner, 1280×640 social preview image, GitHub Actions CI, Dependabot, CODEOWNERS, and issue/PR templates.

### Security
- Removed hardcoded Anvil dev key from `.env.example` and `docker-compose.yml` prior to release.
- Excluded binary ML model artifacts (`*.pkl`) from git; reproducible via `make ml-train`.
