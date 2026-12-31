#!/usr/bin/env sh
# Static analysis helper for TrustVault smart contracts (Slither + Foundry gas report)
set -e
cd "$(dirname "$0")/../contracts"

echo "=== Running Foundry Build & Tests with Gas Report ==="
forge test --gas-report -vv

if command -v slither >/dev/null 2>&1; then
  echo "=== Running Slither Static Analysis ==="
  slither src/ --exclude-informational
else
  echo "NOTE: Slither not installed locally. Install via: pip install slither-analyzer"
fi
