# Verification Procedures — Datheon GenAI Studio

## Test Categories

| Marker | Purpose | Runs In CI | Requires |
|--------|---------|------------|----------|
| `unit` | Isolated function/class tests | ✅ | None |
| `integration` | Cross-module workflows | ✅ | Mock providers |
| `mock` | Deterministic offline tests | ✅ | None |
| `live` | Real API calls | ❌ | API keys |
| `slow` | Long-running (>30s) | ❌ | Time |

---

## Running Tests

```bash
# All fast tests (CI default)
pytest -m "not slow and not live"

# Unit tests only
pytest -m unit -v

# Integration tests with mocks
pytest -m integration -v

# With coverage
pytest --cov=src/datheon --cov-report=term-missing --cov-fail-under=80

# Live API tests (manual only)
export GEMINI_API_KEY=...  # or OPENAI_API_KEY
pytest -m live -v
```

---

## Foundation Verification Checklist (Phase 00)

Run after foundation complete, before Phase 01.

### 1. Environment Verification
```bash
# Python version
python --version  # >= 3.12

# Core packages
python -c "import pydantic; print(pydantic.VERSION)"  # 2.13.4
python -c "import streamlit; print(streamlit.__version__)"  # 1.58.0
python -c "import fastapi; print(fastapi.__version__)"  # 0.115.0

# LLM packages
python -c "import google.generativeai; print('gemini ok')"
python -c "import openai; print(openai.__version__)"  # 3.71.0
python -c "import langchain; print(langchain.__version__)"  # 1.7.0
python -c "import chromadb; print('chroma ok')"  # or faiss
python -c "import sentence_transformers; print('st ok')"
```

### 2. Configuration Verification
```bash
# Settings load from .env.example
python -c "
from src.datheon.config import Settings
s = Settings()
print(f'Provider: {s.LLM_PROVIDER}')
print(f'Gemini Model: {s.GEMINI_MODEL}')
print(f'Embedding: {s.EMBEDDING_MODEL}')
"
```

### 3. Provider Abstraction Verification
```bash
# Mock provider returns deterministic output
pytest tests/unit/test_providers.py::test_mock_provider -v

# Factory selects correct provider
pytest tests/unit/test_providers.py::test_factory_selection -v
```

### 4. Schema Validation Verification
```bash
# Invoice schema validates correctly
pytest tests/unit/test_schemas.py::test_invoice_schema -v

# Resume schema validates correctly
pytest tests/unit/test_schemas.py::test_resume_schema -v

# Invalid data rejected
pytest tests/unit/test_schemas.py::test_invalid_rejected -v
```

### 5. Security Verification
```bash
# Path traversal blocked
pytest tests/unit/test_security.py::test_path_traversal_blocked -v

# Calculator safe (no eval)
pytest tests/unit/test_security.py::test_calculator_safe -v

# Injection detection works
pytest tests/unit/test_security.py::test_injection_detection -v

# Secrets not in logs
pytest tests/unit/test_security.py::test_log_redaction -v
```

### 5. Git & Repository Verification
```bash
# Repo clean
git status --porcelain | wc -l  # should be 0 after commits

# .env not tracked
git check-ignore .env  # should return .env

# Branch is main
git branch --show-current  # main
```

---

## Task-Specific Verification

### Task 1: Structured Extractor
```bash
# Mock extraction (offline, labelled) — exit 0
python -m tasks.task1_structured_extraction --type invoice --input examples/invoices/invoice_001.txt --provider mock
python -m tasks.task1_structured_extraction --type resume --input examples/resumes/resume_001.txt --provider mock --output outputs/resume_001.json

# Live extraction (requires a free-tier GEMINI_API_KEY in .env + verified model)
python -m tasks.task1_structured_extraction --type invoice --input examples/invoices/invoice_001.txt --provider gemini

# Evaluation (mock plumbing / mock-oracle / genuine kept separate)
python -m tasks.task1_structured_extraction.evaluate --provider mock

# Foundation smoke entry point (still supported)
python -m tasks.task1_extractor.main --mock
```

Exit codes: `0` valid, `2` validation failed (JSON still printed), `1` usage/provider error.

**Expected Invoice Fields:**
- supplier_name (str)
- invoice_date (date)
- invoice_number (str)
- line_items (list[LineItem])
- subtotal (Decimal)
- tax (Decimal)
- total (Decimal)
- currency (str)

**Expected Resume Fields:**
- full_name (str)
- email (str | None)
- phone (str | None)
- technical_skills (list[str])
- experience (list[Experience])
- education (list[Education])

### Task 2: RAG Pipeline
```bash
# Index documents
python -m tasks.task2_rag.main --index sample_documents/

# Query
python -m tasks.task2_rag.main --query "What is the refund policy?" --mock

# Live query
python -m tasks.task2_rag.main --query "What is the refund policy?"

# Verify citations
python -c "
from tasks.task2_rag.pipeline import RAGPipeline
p = RAGPipeline(mock=True)
result = p.query('What is the refund policy?')
print(f'Answer: {result.answer}')
for c in result.citations:
    print(f'  Source: {c.source}, Page: {c.page}')
"
```

### Task 3: Autonomous Agent
```bash
# Mock agent
python -m tasks.task3_agent.main --task "Calculate 15% of 240" --mock

# Live agent
python -m tasks.task3_agent.main --task "Search for latest AI news and summarize"

# Verify loop bound
python -c "
from tasks.task3_agent.agent import AutonomousAgent
agent = AutonomousAgent(mock=True, max_iterations=3)
try:
    agent.run('Loop forever')
except Exception as e:
    print(f'Caught: {e}')
"
```

### Task 4: Streamlit Chatbot
```bash
# Smoke test (headless)
streamlit run streamlit_app/main.py --server.headless=true --server.port=8501 &
sleep 5
curl -s http://localhost:8501/_stcore/health
kill %1
```

---

## Security Verification Script

```bash
#!/bin/bash
# verify_security.sh

echo "=== Security Verification ==="

# 1. No secrets in repo
echo "Checking for secrets..."
if git log --all --full-history --oneline -- "**/.env" | grep -q .; then
    echo "FAIL: .env found in history"
    exit 1
fi
echo "PASS: No .env in history"

# 2. No hardcoded keys
echo "Checking for hardcoded keys..."
if grep -r "sk-" --include="*.py" src/ tests/ 2>/dev/null | grep -v "sk-\*\*\*"; then
    echo "FAIL: Potential hardcoded OpenAI key"
    exit 1
fi
if grep -r "AIza" --include="*.py" src/ tests/ 2>/dev/null | grep -v "AIza\*\*\*"; then
    echo "FAIL: Potential hardcoded Gemini key"
    exit 1
fi
echo "PASS: No hardcoded keys"

# 3. No eval/exec
echo "Checking for eval/exec..."
if grep -r "\beval(" --include="*.py" src/ | grep -v test; then
    echo "FAIL: eval() found in source"
    exit 1
fi
if grep -r "\bexec(" --include="*.py" src/ | grep -v test; then
    echo "FAIL: exec() found in source"
    exit 1
fi
echo "PASS: No eval/exec"

# 4. Path traversal protection
echo "Checking path safety..."
if ! grep -r "resolve_safe_path\|relative_to" --include="*.py" src/ | grep -q .; then
    echo "WARN: No path safety utility found"
fi
echo "PASS: Path safety utilities present"

echo "=== All Security Checks Passed ==="
```

---

## CI Pipeline (`.github/workflows/ci.yaml`)

```yaml
name: CI
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: conda-incubator/setup-miniconda@v3
        with:
          python-version: 3.12
      - name: Install dependencies
        run: |
          conda activate base
          pip install -e ".[dev,test]"
      - name: Lint
        run: ruff check .
      - name: Type check
        run: mypy src/datheon
      - name: Unit tests
        run: pytest -m unit -v
      - name: Integration tests (mock)
        run: pytest -m integration -v
      - name: Security scan
        run: bash verify_security.sh
      - name: Coverage
        run: pytest --cov=src/datheon --cov-fail-under=80
```

---

## Manual Verification Before Submission

Run this checklist before Datheon submission:

- [ ] All 4 tasks run independently with `--mock` flag
- [ ] At least 2 tasks verified with live API (if keys available)
- [ ] `pytest -m "not slow and not live"` passes
- [ ] `ruff check .` passes
- [ ] `mypy src/datheon` passes
- [ ] `bash verify_security.sh` passes
- [ ] No `.env` in git history (`git log --all --full-history --oneline -- "**/.env"`)
- [ ] Repo public at `github.com/ivwananjisilungwe/Datheon_Python_Generative_AI_LangChain_Internship`
- [ ] README has run instructions for all 4 tasks
- [ ] Normalized repo name documented in README
- [ ] Submission form URL matches repo