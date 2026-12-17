# Task 1 Interface Specification (Phase 9 — UI readiness, no frontend built)

Task 1 ships a CLI + reusable service. This spec freezes the contract a
future Datheon GenAI Studio frontend (Task 4) will consume, so integrating
it later needs no service rewrite. **No frontend app, dependencies, or
deployment are created in this phase.**

## Stable contract

Request = `datheon.services.extraction.ExtractionConfig`:

| Field | UI control | Values |
|---|---|---|
| `document_type` | Invoice/Resume selector | `invoice`, `resume` |
| input | Text area **or** file upload (`.txt`, `.md`, `.pdf`) | direct text or path |
| `provider` | Provider selector | `mock` (offline demo), `gemini`, `openai` |
| `model` | Advanced text field | provider default when blank |
| `prompt_strategy` | Zero-shot / Few-shot toggle | `zero_shot`, `few_shot` |
| `max_retries` / `max_repairs` | Advanced (bounded, shown read-only defaults) | retries 0–5, repairs 0–2 |
| output | "Download JSON" action | writes inside `PERMITTED_DIRS` |

Response = `ExtractionResult` (`document_type`, `data`, `metadata`).
The UI shows two synchronized previews: a **structured-field view**
(pretty list from `data`) and a **raw JSON view** (`metadata` always
visible: provider, model, status, duration, retries, warnings,
prompt version/engine in `usage`).

## States the UI must render

| State | Trigger (service signal) | UI treatment |
|---|---|---|
| Empty | no text/file chosen | disabled Extract button + hint |
| Loading | request in flight | spinner; show provider + prompt strategy |
| Success | `validation_status=valid` | green badge, previews, Download enabled |
| Success with warnings | `valid_with_warnings` (incl. mock label, consistency, missing-contact) | amber badge; warnings list verbatim |
| Invalid | `data=null`, status `invalid` | red badge; show attempt warnings; offer Retry (same config) |
| Provider unavailable | `ProviderError` (missing key/SDK) | grey "API unavailable" panel with setup hint; Mock still offered |
| Input rejected | `ValueError`/`PermissionError` (empty, oversized, bad extension, path) | inline field error, no request sent |
| Mock mode | `provider=mock` | persistent "MOCK — not a real LLM output" banner |

## Fixtures

- Inputs: `examples/invoices/invoice_001.txt`, `examples/resumes/resume_001.txt`
- Example outputs: `evaluation/results-mock-few_shot.json` (structure
  reference; values are mock payloads) and
  `evaluation/ground_truth/*/*.json` (target shapes for genuine runs).

## Non-goals for Task 1

No upload server, auth, streaming UI, or persistence. File handling stays
behind the service's `PERMITTED_DIRS`/size/extension checks; the future UI
must surface those errors, never bypass them.
