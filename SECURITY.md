# Security & Threat Model (`SECURITY.md`)

## 1. STRIDE Threat Analysis

| Category | Threat | Mitigation Implemented |
| --- | --- | --- |
| **Spoofing** | Account takeover via OTP brute-force or stolen phone | Hashed OTP codes with 10-min TTL & attempt cap; WebAuthn passkeys; rotating refresh tokens; guardian M-of-N recovery with 48-hour time-lock & owner cancel window. |
| **Tampering** | Document altered after upload or in transit | Client-side AES-GCM-256 authenticated encryption; salted SHA-256 hash; sorted-pair keccak256 Merkle root anchored in `AnchorRegistry.sol`. |
| **Repudiation** | Party denies signing rent/loan agreement | Dual cryptographic signatures stored with content hash, timestamp, and append-only `dispute_events` + `audit_logs`. |
| **Information Disclosure** | Server/database leak exposes citizen records | Server stores ciphertext only (never plaintext files); zero PII on-chain; PII regex log redaction (`core/logging.py`); ZK selective disclosure; DP Laplace noise for NGO analytics. |
| **Denial of Service** | Gas draining or API flood | `TrustVaultPaymaster` daily per-account cap & allowlisted target contracts; sliding-window API rate limiter; upload size cap (`MAX_UPLOAD_MB`); offline-first client. |
| **Elevation of Privilege** | Unauthorized contract or API action | Solidity `onlyOwner`, `onlyAnchorer`, `onlyArbitrator`, `ReentrancyGuard`, `Pausable`; FastAPI RBAC guards (`require_roles`); SHA-256 hashed scoped API keys. |

## 2. OWASP Top 10 Review
- **A01 Broken Access Control**: Enforced owner scoping on `/vault`, `/users`, `/consents`, and role decorators on admin flows.
- **A02 Cryptographic Failures**: AES-GCM-256 client encryption, PBKDF2-SHA256 key derivation, Ed25519 DID signatures, zero secrets hardcoded.
- **A03 Injection**: SQLAlchemy parameterized queries; Pydantic strict validation; prompt-injection sanitizer for Contract Assistant.
- **A05 Security Misconfiguration**: Security headers (`X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy`, HSTS on HTTPS).
- **A07 Auth Failures**: Short-lived access JWTs (30m) + rotating refresh tokens stored hashed.
- **A08 Integrity Failures**: Merkle proof verification on public `/verify/{hash}` endpoint.
- **A09 Logging Failures**: `PIIRedactionFilter` masks Aadhaar, PAN, Indian phone numbers, email, and bank account digits before logs emit.

## 3. Smart-Contract Pre-Audit Checklist (for External Audit)
- [ ] Replace inline `SecurityBase.sol` primitives with pinned audited `@openzeppelin/contracts` v5 release before mainnet.
- [ ] Run Slither static analysis (`./scripts/run_slither.sh`) and address all High/Medium/Low findings.
- [ ] Confirm `AnchorRegistry.revokeBatch` and `revokeLeaf` permissions align with consortium governance.
- [ ] Audit `AgreementEscrow.resolveDispute` arbitrator decentralization (multi-sig / DAO arbitration).
- [ ] Audit `RecoveryModule` minimum time-lock (`MIN_TIMELOCK = 1 hours`, default `48 hours`) and guardian rotation flow.
- [ ] Verify `TrustVaultPaymaster` integration against official ERC-4337 v0.7 `EntryPoint` address on target L2.
- [ ] Confirm zero PII or recoverable plaintext hashes are emitted in any contract event.

## 4. Responsible Disclosure Policy
If you discover a security vulnerability in TrustVault:
1. **Do NOT** open a public GitHub issue or publish exploit details before a fix is released.
2. Report privately via **GitHub Security Advisories** (`Security` tab → `Report a vulnerability`) or direct private message to the repository maintainer.
3. Include affected path/contract, minimal reproduction steps (using synthetic data only — never real user documents), and impact assessment.
4. Maintainers aim to acknowledge reports within **72 hours** and coordinate remediation before public disclosure.
5. Note: TrustVault v0.1.0 is an unaudited prototype and does **not** currently offer a paid bug bounty.
