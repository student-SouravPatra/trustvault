# Privacy & India DPDP Act 2023 Compliance (`PRIVACY.md`)

## 1. Data Minimization & Purpose Limitation
- **Zero Personal Data On-Chain**: Smart contracts store only salted ciphertext hashes (`bytes32`), Merkle roots, timestamps, and revocation flags. Names, phone numbers, land coordinates, Aadhaar/PAN, and document contents are **never** written to any blockchain.
- **Client-Side Encryption**: Documents are encrypted inside the user's browser (`AES-GCM-256`) before network upload. The storage server (MinIO/S3) holds opaque ciphertext only.

## 2. Explicit Consent Ledger
- Every user grants explicit DPDP consent during onboarding (recorded in `consents` table).
- Sharing documents creates time-limited consent tokens that users can revoke instantaneously from `/consents` or settings.

## 3. Right to Erasure vs Blockchain Immutability
Under India's Digital Personal Data Protection (DPDP) Act 2023, citizens have the right to request erasure. Blockchains cannot delete historical Merkle roots. TrustVault solves this cryptographically:

$$\text{leaf} = \text{keccak256}\big(\text{SHA256}(\text{doc\_salt} \parallel \text{AES\_GCM\_ciphertext})\big)$$

When a user erases a document or account (`DELETE /api/v1/vault/documents/{id}` or `DELETE /api/v1/users/me`):
1. The encrypted ciphertext object is permanently deleted from MinIO/S3 storage.
2. The per-document random salt (`doc_salt`) and OCR metadata are overwritten/erased in PostgreSQL.
3. The document is marked revoked so public verification returns `Revoked`.
4. Without the ciphertext and random salt, the historical on-chain hash is **mathematically unlinkable** — achieving effective erasure while preserving ledger integrity for other users in the same batch.

## 4. Data Portability & Differentially Private Analytics
- Users can export all stored metadata at any time via `GET /api/v1/users/me/export` (or Settings → Export My Data).
- NGO/community analytics (`GET /api/v1/admin/ngo/dp-stats`) add calibrated **Laplace noise** (`DP_EPSILON=1.0`) to aggregated category counts so individual citizens cannot be re-identified.

## 5. PII Redaction
`apps/api/app/core/logging.py` automatically strips Aadhaar patterns, PAN numbers, Indian phone numbers, emails, and bank account numbers from logs and AI assistant prompts.
