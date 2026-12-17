# Task 1 Submission Guide — reproducing the demonstration

For an evaluator with a fresh clone. Everything below runs **offline**
(mock provider, K0) except the optional genuine-Gemini section.

## 1. Get the code

```bash
git clone https://github.com/ivwananjisilungwe/Datheon_Python_Generative_AI_LangChain_Internship.git
cd Datheon_Python_Generative_AI_LangChain_Internship
git checkout feature/task-01-structured-extraction
```

## 2. Environment (works in Anaconda base, Python 3.14 verified)

```bash
python -m pip install langchain-core pypdf google-genai   # Task 1 essentials only
cp .env.example .env   # no key needed for the offline demonstration
```

## 3. Run the gates

```bash
bash scripts/verify_foundation.sh
# Ruff clean · Mypy clean (40 files) · 76 pytest passed · secret scan PASS · .env untracked
```

## 4. Run the application (mock, labelled)

```bash
python -m tasks.task1_structured_extraction --type invoice \
  --input examples/invoices/invoice_001.txt --provider mock
# exit 0; stderr shows [provider=mock ... status=valid_with_warnings]
# stdout is ExtractionResult JSON (mock payload values are generic by design)

python -m tasks.task1_structured_extraction --type resume \
  --input examples/resumes/resume_001.txt --provider mock \
  --output outputs/resume_001.json
# exit 0; result also written to outputs/resume_001.json
```

Failure behaviour you can verify:

```bash
python -m tasks.task1_structured_extraction --type invoice \
  --input examples/invoices/invoice_001.txt --provider mock \
  --mock-scenario malformed_json --max-retries 1
# exit 2; stdout JSON has data=null, validation_status=invalid (bounded retries)

python -m tasks.task1_structured_extraction --type invoice \
  --input examples/invoices/does_not_exist.txt --provider mock
# exit 1; friendly "Error: ..." on stderr, no traceback
```

## 5. Run the evaluation

```bash
python -m tasks.task1_structured_extraction.evaluate --provider mock
# [few_shot] docs=30 parse=1.000 validation=1.000 exact=0.000 P=0.306 R=0.184 F1=0.230 ...
# (mock = plumbing evidence only; see evaluation/README.md)

python -m tasks.task1_structured_extraction.evaluate --provider mock --mock-oracle
# exact=1.000 (ground truth injected into the mock: wiring upper bound)
```

## 6. Optional: genuine Gemini verification

Requires a free AI Studio key and a currently free-tier model ID — exact
steps in `docs/TASK1.md` §"Exact continuation procedure". Without a key the
genuine evaluation exits `2` with every document `provider_unavailable`
(recorded in `evaluation/results-genuine-few_shot.json`) — that is the
honest pre-key state, not a crash.

## 7. What to inspect

- Schemas + exported JSON Schemas: `src/datheon/schemas/`, `docs/schemas/`
- Prompts (zero/few-shot, LangChain vs fallback): `src/datheon/prompts/`
- Providers (mock scenarios, Gemini/OpenAI boundaries): `src/datheon/providers/`
- Pipeline/service/CLI: `src/datheon/utils/json_parser.py`,
  `src/datheon/services/extraction.py`, `tasks/task1_structured_extraction/`
- Dataset + metrics: `evaluation/`, `src/datheon/evaluation/`
- UI contract for later integration: `docs/TASK1-UI-SPEC.md`
- Checkpoint & gate ledger: `docs/TASK1-CHECKPOINT.md`
