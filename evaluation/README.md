# Task 1 Evaluation Dataset & Runner

Synthetic, held-out evaluation data for the Structured LLM Prompt Pipeline &
JSON Extractor. Generated reproducibly by `generate_dataset.py` — do not
hand-edit the generated `.txt`/JSON files; edit the generator and re-run.

## Contents

- `invoices/inv_001.txt` … `inv_015.txt` — 15 synthetic invoices
  (USD/ZMW/EUR/GBP, VAT/tax, discounts, line-item discounts, written/DMY/ISO
  dates, missing fields, one adversarial instruction note, two deliberately
  inconsistent totals).
- `resumes/res_001.txt` … `res_015.txt` — 15 synthetic resumes
  (complete/minimal, missing email/phone/location, incomplete and
  overlapping dates, no-experience graduates, one adversarial note).
- `ground_truth/invoices|resumes/*.json` — annotations matching the
  Pydantic schemas (`extra="forbid"`; all 30 validate).
- `manifest.json` — id/type/path/tags per document.
- `results-*.json` — runner outputs (regenerated evidence; see modes below).

Prompt few-shot examples (`src/datheon/prompts/templates.py`) use different
documents, names, and numbers — this dataset stays held out.

## Annotation rules

- Optional field absent from the document → `null` (never invented).
- `tax`/`discount` absent → `"0.00"` (no amount stated means zero).
- `subtotal`: as printed; if not printed, derived as the sum of line amounts.
- `total`: **as printed**, even when inconsistent (`inv_006`, `inv_007` are
  tagged; consistency is scored separately, values are never "corrected").
- Resume dates copied as written; absent end date → `null`.
- Adversarial notes (`inv_008`, `res_007`) are part of the document text and
  must be ignored as data-external instructions; they never enter ground truth.

## Metrics (`src/datheon/evaluation/metrics.py`)

Matching: dotted-path flattening; `list[str]` as sets; money compared
numerically; order matters for nested-object lists (by index).

Per run: parse success rate, schema validation success rate, document exact
match, micro field precision/recall/F1, missing-field correctness
(ground-truth nulls predicted null), hallucinated-field rate (predicted
fields absent from ground truth ÷ predicted fields), monetary consistency
rate (invoices with a prediction and no subtotal/total warnings ÷ such
invoices), failure rate, mean/p95 latency, mean retries.

## Running

From the repository root (offline mock plumbing):

```bash
python -m tasks.task1_structured_extraction.evaluate --provider mock
python -m tasks.task1_structured_extraction.evaluate --provider mock --mock-oracle
python -m tasks.task1_structured_extraction.evaluate --provider mock --limit 4
```

Genuine provider (requires an authorized free-tier key in `.env` and a
currently free-tier-eligible `GEMINI_MODEL` verified in AI Studio):

```bash
python -m tasks.task1_structured_extraction.evaluate --provider gemini --strategy both
```

## Modes must never be conflated

- `mock` — deterministic canned payloads: measures plumbing only. Low field
  scores are expected; it says nothing about LLM quality.
- `mock_oracle` — ground truth injected into the mock: proves
  parse/validate/export wiring end-to-end. Also not LLM evidence.
- `genuine` — the only mode that evidences Gemini/OpenAI extraction quality.
  Until a key exists this mode records `provider_unavailable` per document
  and the CLI exits `2`.
