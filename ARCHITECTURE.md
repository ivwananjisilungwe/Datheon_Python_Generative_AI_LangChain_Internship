# Architecture — Datheon GenAI Studio

## Design Principles

1. **Task Independence** — Each official task is a standalone executable
2. **Provider Abstraction** — Swap Gemini ↔ OpenAI without changing task code
3. **Mock-First Testing** — Deterministic tests without API keys
4. **Security by Default** — Bounded execution, validated inputs, no eval
5. **Progressive Enhancement** — Core works offline; live APIs add capability

---

## Module Responsibilities

```
src/datheon/
├── config/                 # Configuration management
│   ├── settings.py         # Pydantic Settings from .env
│   └── constants.py        # Hardcoded limits, defaults
├── providers/              # LLM provider adapters
│   ├── base.py             # AbstractProvider interface
│   ├── gemini.py           # Google Generative AI implementation
│   ├── openai.py           # OpenAI implementation
│   ├── mock.py             # Deterministic mock for tests
│   └── factory.py          # Provider selection & instantiation
├── schemas/                # Pydantic output schemas (Task 1)
│   ├── invoice.py          # Invoice extraction schema
│   ├── resume.py           # Resume extraction schema
│   └── base.py             # Common validation utilities
├── prompts/                # Prompt templates (Task 1)
│   ├── templates.py        # Jinja2 prompt templates
│   ├── few_shot.py         # Few-shot examples
│   └── loader.py           # Template loading/rendering
├── ingestion/              # Document ingestion (Task 2)
│   ├── loader.py           # PDF, TXT, DOCX loaders
│   ├── chunker.py          # Recursive character splitting
│   └── metadata.py         # Document metadata extraction
├── embeddings/             # Embedding interfaces (Task 2)
│   ├── base.py             # EmbeddingProvider interface
│   ├── sentence_transformer.py  # Local sentence-transformers
│   └── mock.py             # Deterministic mock embeddings
├── vectorstores/           # Vector storage (Task 2)
│   ├── base.py             # VectorStore interface
│   ├── chroma.py           # ChromaDB implementation
│   ├── faiss.py            # FAISS implementation
│   └── factory.py          # Backend selection
├── retrieval/              # Retrieval services (Task 2)
│   ├── retriever.py        # Similarity + MMR retrieval
│   ├── reranker.py         # Optional cross-encoder rerank
│   └── citation.py         # Source citation formatting
├── agents/                 # Agent implementations (Task 3)
│   ├── base.py             # BaseAgent with loop control
│   ├── react.py            # ReAct-style agent
│   └── planner.py          # Plan-and-execute agent
├── tools/                  # Agent tools (Task 3)
│   ├── base.py             # Tool interface + validation
│   ├── web_search.py       # DuckDuckGo/Tavily search
│   ├── calculator.py       # Safe math evaluation (no eval)
│   ├── file_reader.py      # Bounded file access
│   └── registry.py         # Tool registry & dispatch
├── memory/                 # Conversation memory (Tasks 3,4)
│   ├── base.py             # Memory interface
│   ├── buffer.py           # In-memory buffer
│   └── summary.py          # Summarization memory
├── api/                    # FastAPI backend (Next.js)
│   ├── routes/             # API endpoints
│   ├── dependencies.py     # FastAPI dependencies
│   └── middleware.py       # Auth, rate limiting, logging
├── security/               # Security utilities
│   ├── secrets.py          # Secret loading/validation
│   ├── paths.py            # Path traversal prevention
│   ├── injection.py        # Prompt injection detection
│   └── limits.py           # Rate limiting, token counting
└── utils/                  # Shared utilities
    ├── logging.py          # Structured logging
    ├── async_utils.py      # Async helpers
    └── serialization.py    # JSON/msgpack helpers
```

---

## Data Flow

### Task 1: Structured Extraction
```
Input Document → Loader → Prompt Template → LLM Provider → Pydantic Validation → JSON Output
                      ↑              ↑
                 Few-shot      Schema
                 Examples      Injection
```

### Task 2: RAG Pipeline
```
Documents → Loader → Chunker → Embedder → VectorStore
                                    ↑
Query → Embedder → Retriever → Reranker → Context → LLM → Grounded Answer + Citations
```

### Task 3: Autonomous Agent
```
User Task → Planner → [Tool Selection → Tool Execution → Observation] × N → Final Answer
                    ↑                              ↑
              Tool Registry                  Loop Guard (MAX_ITERATIONS)
```

### Task 4: Streamlit Chatbot
```
User Message → Session State → Agent/RAG → Streaming Response → UI Update
                    ↑                              ↑
           Conversation History           Source Citations
```

---

## Interfaces

### Provider Interface
```python
class AbstractProvider(Protocol):
    async def complete(self, prompt: str, schema: type[BaseModel]) -> BaseModel: ...
    async def stream(self, prompt: str) -> AsyncIterator[str]: ...
    def count_tokens(self, text: str) -> int: ...
```

### Embedding Interface
```python
class EmbeddingProvider(Protocol):
    def embed_documents(self, texts: list[str]) -> list[list[float]]: ...
    def embed_query(self, text: str) -> list[float]: ...
```

### VectorStore Interface
```python
class VectorStore(Protocol):
    def add_documents(self, docs: list[Document]) -> list[str]: ...
    def similarity_search(self, query: str, k: int) -> list[Document]: ...
    def delete(self, ids: list[str]) -> None: ...
```

### Tool Interface
```python
class BaseTool(Protocol):
    name: str
    description: str
    args_schema: type[BaseModel]
    async def invoke(self, args: BaseModel) -> ToolResult: ...
```

---

## Configuration

All settings via `Settings` (Pydantic Settings from `.env`):

| Setting | Env Var | Default |
|---------|---------|---------|
| LLM Provider | `LLM_PROVIDER` | `gemini` |
| Gemini Model | `GEMINI_MODEL` | `gemini-1.5-flash` |
| OpenAI Model | `OPENAI_MODEL` | `gpt-4o-mini` |
| Embedding Model | `EMBEDDING_MODEL` | `all-MiniLM-L6-v2` |
| Chroma Dir | `CHROMA_PERSIST_DIR` | `./chroma_db` |
| FAISS Dir | `FAISS_INDEX_DIR` | `./faiss_index` |
| Max Agent Iterations | `MAX_AGENT_ITERATIONS` | `10` |
| Permitted Dirs | `PERMITTED_DIRS` | `./sample_documents,./data` |

---

## Security Boundaries

```
┌─────────────────────────────────────────────────────────────┐
│                      APPLICATION                            │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌────────────┐  │
│  │  Task 1  │  │  Task 2  │  │  Task 3  │  │  Task 4    │  │
│  └────┬─────┘  └────┬─────┘  └────┬─────┘  └─────┬──────┘  │
│       │             │             │             │          │
│       └─────────────┼─────────────┼─────────────┘          │
│                     ▼             ▼                        │
│         ┌─────────────────────────────────┐               │
│         │      src/datheon (core)         │               │
│         │  providers, schemas, tools,     │               │
│         │  ingestion, embeddings, agents  │               │
│         └──────────────┬──────────────────┘               │
│                        │                                  │
│         ┌──────────────┴──────────────────┐               │
│         │       SECURITY LAYER            │               │
│         │  path validation, injection     │               │
│         │  detection, rate limits,        │               │
│         │  loop bounds, secret masking    │               │
│         └──────────────┬──────────────────┘               │
│                        │                                  │
│         ┌──────────────┴──────────────────┐               │
│         │      EXTERNAL SERVICES          │               │
│         │  Gemini API  •  OpenAI API      │               │
│         │  DuckDuckGo  •  Tavily API      │               │
│         │  Local FS (bounded)             │               │
│         └─────────────────────────────────┘               │
└─────────────────────────────────────────────────────────────┘
```

---

## Deployment Notes

- **Streamlit (Task 4):** Runs locally, no container needed
- **FastAPI (Next.js backend):** Local dev; Vercel deployment requires serverless adaptation (no persistent Chroma/FAISS on free tier)
- **Next.js frontend:** Separate repo, calls FastAPI endpoints
- **Vector DB:** Local file persistence only; no managed service

---

## Version Compatibility Matrix (Verified)

| Package | Version | Python | Notes |
|---------|---------|--------|-------|
| python | 3.14.6 | — | Anaconda base fallback |
| pydantic | 2.13.4 | 3.14 | Conda package |
| google-generativeai | 0.8.6 | 3.14 | Protobuf 4.25.9 |
| openai | 3.71.0 | 3.14 | Requires jiter 0.19.0 |
| langchain | 1.7.0 | 3.14 | Core 1.9.5 |
| chromadb | 1.5.9 | 3.14 | Building from source |
| faiss-cpu | 1.16.1 | 3.14 | Wheel available |
| sentence-transformers | 4.1.0 | 3.14 | PyTorch dependency |
| tiktoken | 0.9.0 | 3.14 | Building from source |
| streamlit | 1.58.0 | 3.14 | Conda package |
| fastapi | 0.115.0 | 3.14 | Wheel available |