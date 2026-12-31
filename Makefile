.PHONY: setup dev test lint ml-train demo verify-offline contracts-test clean

setup: ## Install API, web dependencies and train reproducible ML models
	python -m pip install -r apps/api/requirements.txt pytest pytest-cov ruff
	cd apps/web && npm install
	$(MAKE) ml-train

ml-train: ## Train reproducible ELA forgery and IsolationForest fraud models locally
	python ml/forgery/train.py --samples 160
	python ml/fraud/train.py --samples 800
	python ml/ocr/eval.py

dev: ## Start full stack via Docker Compose
	docker-compose up --build

demo: ## Seed demo accounts and run offline verification checks
	python -m apps.api.app.scripts.seed
	python scripts/verify_offline.py

test: ## Run API unit tests, contract tests, and offline checks
	python scripts/verify_offline.py
	pytest apps/api/tests -v --cov=apps/api/app
	cd contracts && forge test --gas-report -vv

verify-offline: ## Run zero-network sanity, i18n, Merkle, PII, ML & secret checks
	python scripts/verify_offline.py

contracts-test: ## Compile and test Solidity smart contracts via Foundry
	cd contracts && forge test --gas-report -vv

lint: ## Run Python ruff lint and TypeScript typecheck
	ruff check apps/api/app ml/ scripts/
	cd apps/web && npm run typecheck

clean: ## Remove generated caches and local test databases
	rm -rf data/ apps/api/data/ .pytest_cache/ contracts/out/ contracts/cache/ apps/web/.next/
