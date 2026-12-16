# DATHEON-GENAI-00 — Engineering Foundation Report

**Date:** 2026-12-16 · **Student:** Ivwananji Silungwe · **App ID:** DT-2026-LAFBC
**Status:** Foundation COMPLETE with documented blockers. Tasks 1–4 NOT claimed complete.

## 1. Mission status
Phase 00 executed. Local repositories, environment fallback, architecture, providers
(mock verified; live unverified), security layer, tests and study workspace all in place.
Tasks 1–4 remain stubs except the Task 1 prompt→Pydantic path exercised via mock.

## 2. Workspace locations
| Purpose | Path |
|---|---|
| Official internship project | `~/DEVELOPMENT/PROJECTS/DATHEON/Datheon_Python_Generative_AI_LangChain_Internship` |
| Private study workspace | `~/DEVELOPMENT/PROJECTS/DATHEON/Datheon_GenAI_Personal_Study` |

## 3. Environment and dependency versions (verified)
Python 3.14.6 (Anaconda base — documented fallback), Conda 26.5.3, JupyterLab 4.5.9,
Node v26.13.1, pnpm 12.16.1, Git 2.53.0. Working packages: pydantic 2.13.4,
pydantic-settings 2.14.2, pandas 3.0.3, numpy 2.4.6, streamlit 1.58.0, fastapi 0.165.2,
uvicorn 0.40.0, httpx 0.28.1, protobuf 4.25.9, pytest 9.0.3, ruff 0.15.1, mypy 1.20.2.
Target env spec committed as `environment.yml` (Python 3.12) — creation blocked
(`repo.anaconda.com` HTTP 000). Full matrix with verbatim errors: `docs/DEPENDENCIES.md`.

## 4. Repository status
- Local git initialized, branch `main`, 65 tracked files, working tree clean.
- Commit SHA: `dbd41e547802d05b66dc7e5ae8b61010fd1006f1`
- No remote configured; **no push performed**.
- GitHub creation attempt: `gh repo create … --public` → `GraphQL: Resource not
  accessible by personal access token (createRepository)`. **Manual creation required.**
- Normalized name (GitHub forbids `+`, `&`): `Datheon_Python_Generative_AI_LangChain_Internship`
  vs official request `Datheon_Python_+_Generative_AI_&_LangChain_Internship` — submit-time confirmation flagged in README.

## 5. Architecture and directory structure
Core library `src/datheon/` (config, providers, schemas, prompts, ingestion, embeddings,
vectorstores, retrieval, agents, tools, memory, api, security, utils), independent task
entry points `tasks/task{1..4}_*/`, `streamlit_app/`, `fastapi_app/`, `tests/{unit,integration}/`,
`docs/`, `scripts/`. No microservices; each task stays independently executable.

## 6. AI provider readiness
Gemini + OpenAI adapters behind one `AbstractProvider`; deterministic `MockProvider`
(`is_mock=True`, stream output prefixed `[MOCK RESPONSE …]`). Lazy SDK imports so the
foundation runs without LLM wheels. Missing key/SDK → explicit `ProviderError`, never silent success.

## 7. Genuine API verification
**Not performed — no authorized provider.** Verified `env | grep -c` for
GEMINI/GOOGLE/OPENAI/TAVILY = 0, no `.env` files present. No fabricated success claimed.

## 8. Security controls
Env-only secrets with redaction patterns; path containment via resolved `PERMITTED_DIRS`
(symlink-safe); extension + size allow-lists; AST-whitelist calculator (no eval/exec, rejects
imports/attributes/statements); injection heuristics for direct + document-borne prompts;
`MAX_AGENT_ITERATIONS` bound defined for Phase 03; `.env` gitignored and verified untracked;
no keys in browser code; mock-only test path.

## 9. Automated test results (actual)
`bash scripts/verify_foundation.sh` → Ruff **clean**, mypy **clean (30 files)**,
pytest **25 passed** (unit + integration, mock provider), secret scan **clean**,
`.env` untracked. Two real defects were found and fixed during verification:
Pydantic v2 validator type mismatch in Settings, and calculator leaking `SyntaxError`
instead of `ValueError`. Task 1 mock CLI emitted schema-validated invoice JSON with
`[provider=mock mock=True]`.

## 10. UI/UX design direction
`docs/UIUX.md`: seven surfaces, mandatory loading/empty/error/streaming states, citation
display, accessibility and responsive rules, and an explicit no-fake-data policy. Vercel
constraints stated honestly (no persistent Python/vector DB on free tier).

## 11. Private learning programme status
`Datheon_GenAI_Personal_Study` — own git repo, commit `4e5e13658864b77c4b4e9d3157516186a33229cd`.
16-topic roadmap, honest tracker (**81 `NOT STARTED`, 49 `NOT ASSESSED`**), workflow rules.
Detailed materials deliberately deferred to their implementation phases. Planned private
remote `Datheon_GenAI_Personal_Study` — not created (same token limitation).

## 12. Git commit SHA and push status
Official: `dbd41e5…` (clean). Study: `4e5e136…` (clean). **Nothing pushed anywhere.**
Protected repos untouched: official ML/DS repo at `e5fca1d…` (clean), ML Personal Study at
`0c4ecfd…` (clean). No Vercel changes.

## 13. Expenditure
**K0.** No purchases, billing, domains, cloud compute, sudo installs or paid APIs.

## 14. Outstanding blockers
1. GitHub token cannot create repos → create both repos manually, then add remotes.
2. No `.env`/API keys → live Gemini/OpenAI verification impossible; mock path used instead.
3. Python 3.14 wheel gaps (grpcio, chroma-hnswlib, tiktoken, lxml) + unreachable conda repo.
4. Submission-name confirmation for the normalized repository name.

## 15. Recommended next phase
**DATHEON-GENAI-01 — Task 1:** document loading (PDF/TXT), few-shot prompt hardening,
live Gemini verification once a free key exists, structured-output retry/repair, and
Task 1 tests against both mock and live providers.
