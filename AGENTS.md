# AGENTS.md — Datheon GenAI Studio Development Instructions

## Purpose
This file instructs AI coding agents (FORGE, subagents) on how to work in this repository. It is **not** for human developers.

---

## Repository Context

- **Project:** Datheon Python + Generative AI & LangChain Internship (DT-2026-LAFBC)
- **Student:** Ivwananji Silungwe, Mulungushi University
- **Deadline:** 13 January 2027
- **Expenditure:** K0 — no paid services, APIs, cloud GPU, domains, sudo installs
- **Target:** Complete all 4 official tasks + Next.js portfolio frontend

---

## Execution Mode Selection

**Default: STANDARD** — Multi-file changes, feature work, refactors.

| Signal | FAST | STANDARD | CRITICAL |
|--------|------|----------|----------|
| Files | 1 | 2–5 | 6+ / cross-system |
| Sensitivity | Docs, comments | Standard code | Auth, secrets, payments, DB migrations |
| Git impact | No commit | Feature branch commit | Main/production commit |

**Auto-selected per task.** Do not ask user to choose.

---

## Phase Gates (STANDARD mode)

1. **Plan & Approve** — Present consolidated plan with slices, single approval gate
2. **Execute** — Live todowrite, one in_progress at a time, rollback snapshot before changes
3. **Quality Gates** (all must pass):
   - `ruff check .` (lint)
   - `mypy src/datheon` (type check)
   - `pytest -m unit` (unit tests)
   - `pytest -m integration` (integration tests)
   - Security scan (AgentShield equivalent)
   - Real-surface proof (run CLI, hit endpoint)
4. **Commit** — Only when explicitly requested; `git add` relevant files only
5. **Push** — **Never push without explicit user approval** (ALL modes)

---

## Project Conventions

### Python
- Target: Python 3.12+ (currently 3.14.6 in Anaconda base)
- Style: Ruff (line-length 100, double quotes)
- Types: MyPy (strict=false, ignore_missing_imports=true)
- Tests: pytest with markers (unit, integration, slow, mock, live)

### Architecture
- **Modular, not microservices** — Each task independently executable
- **Provider-agnostic** — Common interface for Gemini/OpenAI
- **Mock-first** — Deterministic offline tests via mock providers
- **Security by default** — No eval/exec, bounded paths, rate limits

### Directory Structure
```
src/datheon/           # Core library (importable)
tasks/                 # Independent task entry points
streamlit_app/         # Task 4 UI
fastapi_app/           # Backend for Next.js
tests/                 # Unit + integration
sample_documents/      # Gitignored test files
docs/                  # Technical docs
```

### Dependency Management
- `pyproject.toml` single source of truth
- Pin verified compatible versions
- No unpinned dependencies in production code

---

## Task Boundaries

| Task | Module | Entry Point | Dependencies |
|------|--------|-------------|--------------|
| 1 | `tasks.task1_extractor` | `python -m tasks.task1_extractor.main` | providers, schemas, prompts |
| 2 | `tasks.task2_rag` | `python -m tasks.task2_rag.main` | ingestion, embeddings, vectorstores, retrieval |
| 3 | `tasks.task3_agent` | `python -m tasks.task3_agent.main` | agents, tools, memory |
| 4 | `streamlit_app` | `streamlit run streamlit_app/main.py` | All above + streamlit |

**No task imports another task's runtime.** Shared code lives in `src/datheon/`.

---

## Security Rules (Non-negotiable)

1. **Never** commit `.env`, API keys, secrets
2. **Never** use `eval()`, `exec()`, `subprocess` with shell=True
3. **Never** read/write outside `PERMITTED_DIRS`
4. **Never** allow unbounded agent loops (`MAX_AGENT_ITERATIONS`)
5. **Never** log prompts/responses containing secrets
6. **Always** validate tool arguments with Pydantic
7. **Always** use mock providers in tests

---

## Testing Requirements

- Unit tests for every public function in `src/datheon/`
- Integration tests for each task entry point
- Mock provider tests must pass offline
- Live API tests marked `live` — only run manually with keys
- Coverage target: ≥80% on `src/datheon/`

---

## Documentation Standards

- Docstrings on all public classes/functions (Google style)
- Architecture decisions in `docs/adr/`
- API contracts in `docs/api/`
- User-facing docs in `docs/user/`

---

## Git Workflow

- Main branch: `main` (protected)
- Feature branches: `feat/task-N-description`
- Commits: Conventional (`feat:`, `fix:`, `docs:`, `test:`, `refactor:`)
- **No force push to main**
- PR required for main (even solo)

---

## Environment

- Anaconda base env (fallback from failed conda create)
- Python 3.14.6 with pinned compatible packages
- Virtual env at `.venv-datheon-genai` available but not primary

---

## Blocker Escalation

If a task cannot proceed due to:
- Missing API keys → Report blocker, implement mock fallback
- Network blocked → Use cached wheels, mock providers
- Python version incompatibility → Document, find alternative package
- Token permission denied → Report manual step required

**Do not fabricate successful integration.** Report genuine status.

---

## Next Phase Reference

After foundation (DATHEON-GENAI-00), next phase is **DATHEON-GENAI-01** — Task 1 implementation.