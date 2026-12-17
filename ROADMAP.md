# Engineering Roadmap — Datheon GenAI Studio

## Phase Overview

| Phase | ID | Focus | Target Date |
|-------|-----|-------|-------------|
| 00 | DATHEON-GENAI-00 | Engineering Foundation | Dec 16, 2026 |
| 01 | DATHEON-GENAI-01 | Task 1: Structured LLM Pipeline | Dec 20, 2026 |
| 02 | DATHEON-GENAI-02 | Task 2: RAG Pipeline | Dec 27, 2026 |
| 03 | DATHEON-GENAI-03 | Task 3: Autonomous Agent | Jan 3, 2027 |
| 04 | DATHEON-GENAI-04 | Task 4: Streamlit Chatbot | Jan 8, 2027 |
| 05 | DATHEON-GENAI-05 | Next.js Frontend + Integration | Jan 12, 2027 |
| 06 | DATHEON-GENAI-06 | Submission & Polish | Jan 13, 2027 |

---

## Phase 00: Engineering Foundation (DATHEON-GENAI-00) — **IN PROGRESS**

### Completed
- [x] Environment inspection (Python 3.14.6, Anaconda base, Node.js 26, pnpm 12, Git 2.53)
- [x] Dependency compatibility verified (pydantic 2.13.4, streamlit 1.58, fastapi 0.165)
- [x] LLM packages installing (google-generativeai, openai, langchain, chromadb, faiss-cpu, sentence-transformers, duckduckgo-search)
- [x] Git repository initialized at `~/DEVELOPMENT/PROJECTS/DATHEON/Datheon_Python_Generative_AI_LangChain_Internship`
- [x] Branch renamed to `main`
- [x] Foundation files created:
  - `.gitignore`
  - `.env.example`
  - `pyproject.toml` (pinned dependencies, dev/test extras)
  - `README.md` (with normalized repo name documentation)
  - `AGENTS.md` (agent instructions)
  - `ARCHITECTURE.md` (module responsibilities, data flows, interfaces)
  - `SECURITY.md` (threat model, secret management, injection protection, path safety, calculator, loop bounds, rate limits)

### Completed in Phase 00 (verified 2026-12-16)
- [x] Core module structure (`src/datheon/`) created
- [x] Configuration implemented (`config/settings.py`, tested)
- [x] Provider abstraction implemented (`providers/` base + factory)
- [x] Mock providers implemented and tested offline (clearly labelled)
- [x] Security utilities implemented (paths, injection, redaction, safe calculator, bounded file reader)
- [x] Foundation tests created — 25 passed (`bash scripts/verify_foundation.sh`)
- [x] Verification suite run: ruff clean, mypy clean, pytest 25 passed, secret scan clean
- [x] Dependency compatibility matrix documented (`docs/DEPENDENCIES.md`)

### Blockers (see `docs/DEPENDENCIES.md` for evidence)
- Conda `datheon-genai` (Python 3.12) creation blocked — `repo.anaconda.com` unreachable; Anaconda base (3.14.6) is the documented fallback
- LLM SDK wheels missing for Python 3.14 (grpcio, chroma-hnswlib); `duckduckgo-search` lxml download incomplete (network)
- No API keys set (GEMINI/OPENAI/TAVILY all unset) — live verification blocked; mock path verified instead

### Fallback Plan
- If chromadb fails: Use FAISS as primary vector store (wheel available)
- If tiktoken fails: Use character-based chunking approximation for tests

---

## Phase 01: Task 1 — Structured LLM Pipeline (DATHEON-GENAI-01)

### Scope
- Provider abstraction with Gemini/OpenAI + mock
- Pydantic schemas for Invoice & Resume extraction
- Jinja2 prompt templates with few-shot examples
- Independent CLI: `python -m tasks.task1_structured_extraction` (foundation smoke remains at `tasks.task1_extractor.main`)

### Deliverables
```
src/datheon/
├── providers/ (base, gemini, openai, mock, factory)
├── schemas/ (invoice, resume, base)
├── prompts/ (templates, few_shot, loader)
tasks/task1_extractor/
├── main.py
├── extractor.py
tests/
├── unit/test_schemas.py
├── unit/test_providers.py
├── unit/test_prompts.py
├── integration/test_task1.py
sample_documents/
├── invoice_sample.pdf
├── resume_sample.pdf
```

### Acceptance Criteria
- [x] Mock provider returns deterministic structured output
- [ ] Live Gemini produces valid JSON matching schema — **pending free key + model verification** (see `docs/TASK1.md`)
- [x] CLI extracts invoice fields (supplier, date, line_items, total) via the mock pipeline end-to-end
- [x] CLI extracts resume fields (name, email, skills, experience) via the mock pipeline end-to-end
- [x] All unit tests pass (`pytest -m unit`)
- [x] Integration test passes with mock (`pytest -m integration`)

---

## Phase 02: Task 2 — RAG Pipeline (DATHEON-GENAI-02)

### Scope
- Document loaders (PDF, TXT, DOCX)
- Recursive chunking with overlap
- Embedding provider (sentence-transformers local + mock)
- Vector store abstraction (ChromaDB + FAISS)
- Retrieval with MMR + optional reranking
- Source citation formatting
- Independent CLI: `python -m tasks.task2_rag.main`

### Deliverables
```
src/datheon/
├── ingestion/ (loader, chunker, metadata)
├── embeddings/ (base, sentence_transformer, mock)
├── vectorstores/ (base, chroma, faiss, factory)
├── retrieval/ (retriever, reranker, citation)
tasks/task2_rag/
├── main.py
├── pipeline.py
tests/
├── unit/test_ingestion.py
├── unit/test_embeddings.py
├── unit/test_vectorstores.py
├── unit/test_retrieval.py
├── integration/test_task2.py
```

### Acceptance Criteria
- [ ] PDF/TXT/DOCX loaded and chunked correctly
- [ ] Embeddings generated locally (no API call)
- [ ] Documents stored and retrieved from ChromaDB/FAISS
- [ ] Query returns grounded answer with page citations
- [ ] Mock embedding provider works offline
- [ ] All unit + integration tests pass

---

## Phase 03: Task 3 — Autonomous Agent (DATHEON-GENAI-03)

### Scope
- ReAct-style agent with loop guard
- Tool registry with argument validation
- Web search tool (DuckDuckGo + optional Tavily)
- Safe calculator tool (AST-based, no eval)
- Bounded file reader tool
- Conversation memory (buffer + summarization)
- Independent CLI: `python -m tasks.task3_agent.main`

### Deliverables
```
src/datheon/
├── agents/ (base, react, planner)
├── tools/ (base, web_search, calculator, file_reader, registry)
├── memory/ (base, buffer, summary)
tasks/task3_agent/
├── main.py
├── agent.py
tests/
├── unit/test_tools.py
├── unit/test_agent.py
├── unit/test_memory.py
├── integration/test_task3.py
```

### Acceptance Criteria
- [ ] Agent plans multi-step task
- [ ] Web search returns structured results
- [ ] Calculator evaluates arithmetic safely
- [ ] File reader accesses only permitted directories
- [ ] Loop terminates at `MAX_AGENT_ITERATIONS`
- [ ] Memory preserves context across turns
- [ ] All tests pass

---

## Phase 04: Task 4 — Streamlit Chatbot (DATHEON-GENAI-04)

### Scope
- Streamlit UI with chat interface
- Streaming responses from LLM
- Session state management
- Conversation history persistence
- RAG mode (Task 2) + Agent mode (Task 3) toggle
- Source citation display
- Error handling + loading states

### Deliverables
```
streamlit_app/
├── main.py
├── components/
│   ├── chat.py
│   ├── sidebar.py
│   ├── citations.py
│   └── streaming.py
├── state.py
tests/
├── integration/test_streamlit.py (smoke test)
```

### Acceptance Criteria
- [ ] Chat UI renders and accepts input
- [ ] Streaming tokens display progressively
- [ ] RAG mode answers with citations
- [ ] Agent mode executes multi-step tasks
- [ ] History persists across refreshes
- [ ] Error states display gracefully
- [ ] Runs locally: `streamlit run streamlit_app/main.py`

---

## Phase 05: Next.js Frontend (DATHEON-GENAI-05)

### Scope
- Separate Next.js 14+ project (App Router)
- Tailwind CSS + shadcn/ui components
- FastAPI backend integration
- Responsive dashboard layout
- Task-specific workspaces
- Vercel deployment configuration

### Deliverables
```
frontend/ (separate repo or subdirectory)
├── app/
│   ├── layout.tsx
│   ├── page.tsx (dashboard)
│   ├── extractor/page.tsx
│   ├── rag/page.tsx
│   ├── agent/page.tsx
│   └── chat/page.tsx
├── components/
├── lib/api.ts
├── tailwind.config.ts
├── vercel.json
```

### Acceptance Criteria
- [ ] Dashboard loads and navigates to workspaces
- [ ] Extractor workspace calls FastAPI /extract
- [ ] RAG workspace calls FastAPI /query
- [ ] Agent workspace calls FastAPI /agent
- [ ] Chat workspace streams from FastAPI
- [ ] Responsive on mobile/desktop
- [ ] Deploys to Vercel (static + serverless functions)

---

## Phase 06: Submission & Polish (DATHEON-GENAI-06)

### Checklist
- [ ] All 4 tasks independently executable
- [ ] Public GitHub repo: `Datheon_Python_Generative_AI_LangChain_Internship`
- [ ] README with run instructions
- [ ] Submission form filled with repo URL
- [ ] Optional: LinkedIn post tagging @Datheon
- [ ] 24-hour edit window respected
- [ ] Deadline met: Jan 13, 2027

---

## Risk Register

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| Python 3.14 package incompatibilities | High | High | Use Anaconda base; FAISS over Chroma; mock providers |
| No API key available | Medium | High | Mock providers complete; live verification optional |
| ChromaDB build failure | Medium | Medium | FAISS primary, Chroma secondary |
| Network blocked to PyPI/conda | Low | High | Pre-cache wheels; vendor dependencies if needed |
| Datheon repo name rejection | Low | Medium | Document normalized name; confirm before submit |
| Time overrun | Medium | High | Daily milestones; cut scope to 3 tasks if needed |

---

## Success Metrics

- All 4 tasks ✅ working independently
- Test coverage ≥80% on `src/datheon/`
- Zero security findings (secrets, path traversal, injection)
- Submitted before deadline
- K0 expenditure maintained