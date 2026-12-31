# TrustVault Architecture (`ARCHITECTURE.md`)

## 1. Layered Design

1. **Client Layer (`apps/web/`)**
   - Next.js 15 App Router, React 19, Tailwind CSS v4, CSS design tokens supporting Light/Dark/High-Contrast/Font scaling.
   - Offline-first via Service Worker (`public/sw.js`) + IndexedDB (`Dexie` in `src/lib/db.ts`).
   - Client-side cryptography (`src/lib/crypto.ts`): generates per-document `AES-GCM-256` DEK, encrypts locally, wraps DEK via PBKDF2-derived Master Key, computes salted SHA-256 hash of ciphertext.
   - Progressive Experience Modes (`beginner`, `intermediate`, `pro`) powered by `AppProvider`.
   - Zero-JS-heavy libraries on the landing route to keep initial bundle lean for low-end Android devices.

2. **API & Domain Layer (`apps/api/app/`)**
   - FastAPI + Pydantic v2 + SQLAlchemy 2.0 (22+ tables matching PostgreSQL 16 + Alembic).
   - Security middleware (`SecurityHeadersMiddleware`, `RateLimitMiddleware`), PII-redacting logging filter (`core/logging.py`), JWT + rotating refresh tokens, RBAC dependencies.
   - Swappable adapters: `StorageAdapter` (MinIO/S3 or local), `ChainAdapter` (Anvil / Polygon Amoy / Base Sepolia / Arbitrum Sepolia), `OTPProvider`, `SMSProvider`, `RemittanceRailProvider`, `LLMProvider` (local rules / Ollama).

3. **Blockchain & Cryptography Layer (`contracts/` & `apps/api/app/chain/`)**
   - Sorted-pair `keccak256` Merkle batching (`merkle.py` mirrors Solidity `MerkleProofLib.verify`).
   - Core immutable contracts: `AnchorRegistry`, `AgreementEscrow`, `CredentialRegistry`, `RecoveryModule`, `TrustVaultAccount`, `TrustVaultPaymaster`.
   - Only salted ciphertext hashes and Merkle roots touch the ledger.

4. **AI / Privacy Layer (`apps/api/app/ml/`, `ml/`, `zk/`)**
   - **OCR**: Tesseract adapter + multilingual layout extractor.
   - **Forgery Pre-Check**: Error-Level Analysis (ELA) + spatial grid anomaly classifier.
   - **Contract Assistant**: Grounded clause-explainer with prompt-injection sanitization, citation verifier, and legal-advice refusal guard.
   - **Fraud Detection**: `IsolationForest` trained on remittance patterns with plain-language explanations.
   - **W3C Identity**: Ed25519 `did:key` generation, VC issuance, and signature verification.
   - **Zero-Knowledge**: `zk/circuits/eligibility.circom` + proof bundle generator/verifier.
