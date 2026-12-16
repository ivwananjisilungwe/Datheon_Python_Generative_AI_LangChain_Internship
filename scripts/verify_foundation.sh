#!/usr/bin/env bash
# Foundation verification: lint + types + tests + secret scan.
# Exit non-zero on first failing gate. No live API calls are made.
set -euo pipefail
cd "$(dirname "$0")/.."

PY="${HOME}/anaconda3/bin/python"
export PYTHONDONTWRITEBYTECODE=1

echo "== Ruff =="
"${HOME}/anaconda3/bin/ruff" check src tests tasks streamlit_app fastapi_app

echo "== Mypy =="
"${HOME}/anaconda3/bin/mypy" src/datheon

echo "== Pytest (offline, mock providers) =="
"${PY}" -m pytest -q

echo "== Secret scan (src/ only; test guard strings live in tests/) =="
if grep -rnE 'sk-proj-|AIzaSy|ghp_' src/ ; then
  echo "FAIL: possible hardcoded secret in src/"
  exit 1
fi
echo "PASS: no hardcoded secret patterns in src/"

echo "== .env must not be tracked =="
if git ls-files --error-unmatch .env >/dev/null 2>&1; then
  echo "FAIL: .env is tracked by git"
  exit 1
fi
echo "PASS: .env not tracked"

echo "ALL FOUNDATION CHECKS PASSED"
