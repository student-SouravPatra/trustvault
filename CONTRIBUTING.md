# Contributing to TrustVault (`CONTRIBUTING.md`)

Thank you for helping build affordable, verifiable digital trust!

## Adding a New Language
TrustVault is config-driven for internationalization:
1. Create `apps/web/messages/{code}.json` copied from `en.json` and translate all keys.
2. Add the locale entry (`code`, `label`, `native`, `speechTag`) to `apps/web/src/i18n/config.ts`.
3. Import and register the message bundle in `apps/web/src/lib/app-context.tsx`.

## Branching, Commits & Review
- Branch off `main` using `feat/...`, `fix/...`, or `docs/...`.
- Use [Conventional Commits](https://www.conventionalcommits.org/): `feat(web): ...`, `feat(api): ...`, `feat(contracts): ...`, `feat(ml): ...`, `fix(...)`, `test(...)`, `docs(...)`, `ci(...)`, `chore(...)`.
- PRs require passing CI checks (`api-and-ml`, `contracts`, `web`, `secret-scan`) and adherence to the PR safety checklist.

## Code Quality Rules
- Never commit secrets, `.env` files, or private keys.
- Maintain zero personal data (PII) on-chain and ensure logs pass through `redact_pii`.
- Every ML decision must log `model_version` and provide plain-language explanations.
- Keep initial landing page JS lean for low-end Android devices.

## Running Checks
```bash
pytest apps/api/tests -v
python ml/forgery/train.py --samples 160
python ml/fraud/train.py --samples 800
cd apps/web && npm run typecheck && npm run build
cd contracts && forge test --gas-report -vv
```
