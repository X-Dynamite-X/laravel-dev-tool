#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

echo "==> 1. Compiling Python modules..."
python3 -m py_compile ui/*.py

echo "==> 2. Syntax-checking JavaScript frontend files..."
for f in ui/web/*.js; do
  node --check "$f"
done

echo "==> 2b. Looking for undefined names in the frontend..."
node scripts/js_undefined.cjs

echo "==> 3. Syntax-checking Bash core scripts..."
bash -n bin/laravel-dev core/*.sh

echo "==> 4. Verifying 100% Arabic i18n dictionary parity..."
python3 scripts/i18n_check.py

echo "==> 5. Running Python automated test suite..."
python3 -m unittest discover -s tests -v

echo "All checks and tests passed successfully! 🎉"
