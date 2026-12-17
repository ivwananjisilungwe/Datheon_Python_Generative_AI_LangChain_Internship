# TASK1-CHECKPOINT — DATHEON-GENAI-01 persistent mission checkpoint

Concise ledger for resuming this mission across sessions. Updated
2026-12-17 during implementation. Official-work status only (the private
learning programme lives in `Datheon_GenAI_Personal_Study`).

## Mission status

**IMPLEMENTED OFFLINE — LIVE VERIFICATION PENDING (NVIDIA timeout on complex tasks)**
All offline/mock engineering complete. NVIDIA Nemotron 3 Ultra tested but
times out on complex structured extraction (>60s per request). Genuine
Gemini gate blocked on free key + model verification; LangChain genuinely
executes; see `docs/TASK1.md`.

## Branches & base

- Official: `feature/task-01-structured-extraction` (base `main` 1355c0c;
  prior session commit e7a3aa6 schemas/prompts/pipeline; this mission's
  commits cherry-picked on top — see git log. Rollback snapshot of the
  pre-existing dirty WIP was saved outside the repo before edits.)
- Remote: `origin/feature/task-01-structured-extraction` (push at
  completion of this mission; final SHAs in the mission report).

## Phase ledger

| Phase | State | Notes |
|---|---|---|
| 1 Inspection/baseline | DONE | Found prior WIP (service+CLI, CLI syntax error); baseline 25 tests |
| 2 Schemas | DONE | Strict `extra=forbid`, Decimal, date/currency normalization, nullable email; inconsistent totals = warnings, not rejection; JSON Schemas exported to `docs/schemas/` |
| 3 Input processing | DONE | txt/md/pdf(pypdf), traversal/symlink/size guards; real text-PDF + scanned-PDF paths tested |
| 4 Prompts | DONE | v1.1.0, zero/few-shot, missing/inconsistent examples; genuine LangChain builder + labelled fallback |
| 5 Providers | DONE (mock/genuine-code) | 9 deterministic mock scenarios; Gemini on current `google-genai` SDK (structured output, timeouts, usage, redaction); OpenAI boundary preserved, no paid calls |
| 6 Parse/validate/repair | DONE | Text-level pipeline, bounded repairs (≤1) inside bounded retries (≤3+1) |
| 7 Service | DONE | Config-validated, model passthrough, safe export, injection warnings |
| 8 CLI | DONE | `--type/--input/--provider/...`, exit codes 0/2/1, `python -m tasks.task1_structured_extraction` works |
| 9 UI readiness | DONE | `docs/TASK1-UI-SPEC.md` contract + states; no frontend built |
| 10 Dataset | DONE | 15+15 synthetic held-out, manifest + annotation rules, generator script |
| 11 Evaluation | DONE (mock/oracle) | Mock F1 .230 plumbing; oracle exact 1.000, monetary 13/15; genuine blocked (no key) — files in `evaluation/results-*.json` |
| 12 Security/reliability | DONE | 9 dedicated tests: traversal, symlink in/out, oversize, redaction, timeout, missing-key, injection-as-data |
| 13 Verification | DONE | **76 pytest passed**, Ruff clean, Mypy clean (40 files), secret scan clean |
| 14 Docs | DONE | `docs/TASK1.md`, `docs/TASK1-SUBMISSION.md`, this checkpoint; README/ROADMAP/VERIFICATION/DEPENDENCIES updated |

## Blockers (exact)

1. **NVIDIA Nemotron 3 Ultra (`stepfun-ai/step-5-preview`) times out on complex structured extraction tasks** (>60s per request with full pipeline). Works for simple text completion (<2s). This is the primary blocker for genuine verification.

2. `GEMINI_API_KEY` empty in local `.env` → genuine Gemini requests cannot run (fallback option if NVIDIA timeout cannot be resolved).

3. `GEMINI_MODEL=gemini-1.5-flash` (placeholder default) is not on Google's
   Dec 2026 free-tier list → user must pick a currently-free model ID in
   AI Studio once a key exists. No ID was guessed/hardcoded.

4. `openai` SDK not installed (by design, K0); OpenAI boundary raises an
   actionable error. Gemini is the intended genuine path if NVIDIA timeout cannot be resolved.

## Next actions (in order)

**Primary (recommended):** Switch to Gemini for genuine verification
1. User adds free key + verified model to `.env` (`docs/TASK1.md` procedure: get key from AI Studio, pick free Flash/Flash-Lite model).
2. Set `LLM_PROVIDER=gemini` in `.env`.
6. Run genuine invoice + resume CLI; run genuine evaluation `--strategy both`.
7. Update gate table/results in `docs/TASK1.md`; commit; integrate toward
   `main` per repo policy. Do not start Task 2 without authorization.

**Alternative (if NVIDIA must be used):**
- Investigate NVIDIA API timeout settings / simpler prompts / shorter timeouts
- Would require significant prompt engineering to fit within timeout limits
