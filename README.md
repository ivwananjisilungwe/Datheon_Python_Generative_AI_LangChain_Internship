# Datheon Python + Generative AI & LangChain Internship

**Student:** Ivwananji Silungwe  
**Programme:** BSc Computer Science  
**Institution:** Mulungushi University, Zambia  
**Internship ID:** DT-2026-LAFBC  
**Start Date:** 16 December 2026  
**Deadline:** 13 January 2027  
**Target:** Complete all four official tasks  
**Expenditure:** K0

---

## Repository Name Normalization

The official submission form requests repository name:
> `Datheon_Python_+_Generative_AI_&_LangChain_Internship`

GitHub repository names **do not support** `+`, `&`, or spaces. The normalized name used for this repository is:

> **`Datheon_Python_Generative_AI_LangChain_Internship`**

This normalization replaces `+` and `&` with underscores and removes spaces. **Submission-name confirmation required** before final submission to Datheon dashboard.

---

## Project Overview

This repository implements the four official tasks for the Datheon Python + Generative AI & LangChain Internship:

| Task | Title | Status | Deliverable |
|------|-------|--------|-------------|
| 1 | Structured LLM Prompt Pipeline & JSON Extractor | 🔄 Planned | Independent extraction script |
| 2 | Document Q&A Assistant with RAG & Vector Embeddings | 🔄 Planned | Independent RAG pipeline |
| 3 | Multi-Tool Autonomous AI Agent | 🔄 Planned | Independent console agent |
| 4 | Interactive Full-Stack AI Chatbot with Streamlit | 🔄 Planned | Working browser application |

**Additional Portfolio Objective:** Develop a professional Next.js frontend (Datheon GenAI Studio) integrating all four capabilities — supplements, not replaces, the official Streamlit deliverable.

---

## Architecture

```
datheon-genai-studio/
├── src/datheon/                    # Core library
│   ├── config/                     # Configuration management
│   ├── providers/                  # LLM provider adapters
│   ├── schemas/                    # Pydantic output schemas
│   ├── prompts/                    # Prompt templates
│   ├── ingestion/                  # Document ingestion pipeline
│   ├── embeddings/                 # Embedding interfaces
│   ├── vectorstores/               # Vector storage interfaces
│   ├── retrieval/                  # Retrieval services
│   ├── agents/                     # Agent implementations
│   ├── tools/                      # Agent tools (search, calc, file)
│   ├── memory/                     # Conversation memory
│   ├── api/                        # FastAPI integration
│   └── security/                   # Security utilities
├── tasks/                          # Independently executable task scripts
│   ├── task1_extractor/
│   ├── task2_rag/
│   ├── task3_agent/
│   └── task4_chatbot/
├── streamlit_app/                  # Task 4 Streamlit application
├── fastapi_app/                    # FastAPI backend for Next.js
├── tests/                          # Unit & integration tests
├── sample_documents/               # Test documents (gitignored)
├── docs/                           # Technical documentation
├── scripts/                        # Utility scripts
├── .github/workflows/              # CI/CD
├── pyproject.toml
├── .env.example
├── .gitignore
├── AGENTS.md
├── SECURITY.md
├── ARCHITECTURE.md
├── ROADMAP.md
└── VERIFICATION.md
```

Each official task remains **independently executable** — no task depends on another's runtime.

---

## Quick Start

### Prerequisites

- Python 3.12+ (tested on 3.14.6 via Anaconda)
- Git
- API key for Google Gemini (free: <https://aistudio.google.com/apikey>) or OpenAI

### Installation

```bash
# Clone
git clone https://github.com/ivwananjisilungwe/Datheon_Python_Generative_AI_LangChain_Internship.git
cd Datheon_Python_Generative_AI_LangChain_Internship

# Create environment (conda recommended)
conda create -n datheon-genai python=3.12 -y
conda activate datheon-genai

# Or use existing compatible environment
# conda activate base  # if base has required packages

# Install dependencies
pip install -e ".[dev]"

# Configure
cp .env.example .env
# Edit .env with your API keys
```

### Run Tasks (once implemented)

```bash
# Task 1: Structured extraction (implemented; see docs/TASK1.md)
python -m tasks.task1_structured_extraction --type invoice --input examples/invoices/invoice_001.txt --provider mock
python -m tasks.task1_structured_extraction --type resume --input examples/resumes/resume_001.txt --provider mock --output outputs/resume_001.json
python -m tasks.task1_structured_extraction --type invoice --input examples/invoices/invoice_001.txt --provider gemini

# Task 1: Evaluation (mock plumbing / oracle / genuine modes kept separate)
python -m tasks.task1_structured_extraction.evaluate --provider mock

# Task 2: RAG Q&A
python -m tasks.task2_rag.main --query "What is the refund policy?" --docs sample_documents/

# Task 3: Autonomous agent
python -m tasks.task3_agent.main --task "Research the latest AI trends"

# Task 4: Streamlit chatbot
streamlit run streamlit_app/main.py
```

### Run Tests

```bash
# All tests
pytest

# Unit tests only
pytest -m unit

# Integration tests
pytest -m integration

# With coverage
pytest --cov=src/datheon --cov-report=html
```

---

## AI Provider Readiness

| Provider | SDK | Free Tier | Status |
|----------|-----|-----------|--------|
| Google Gemini | `google-genai` (current SDK) | Free tier exists — verify the exact model ID in AI Studio | Implemented; live check pending a free key in `.env` |
| OpenAI | `openai` | ❌ Requires credits | Available |

**Current configuration:** Gemini primary (free tier). Mock providers implemented for deterministic offline testing.

---

## Security

See [SECURITY.md](SECURITY.md) for:
- Environment-based secret management
- Prompt injection protection
- Path traversal prevention
- Safe file access boundaries
- Agent loop bounds
- API rate limiting
- Secret exclusion from logs/history

---

## Development

### Code Quality

```bash
# Format
ruff format .

# Lint
ruff check .

# Type check
mypy src/datheon

# Pre-commit
pre-commit run --all-files
```

### Project Structure Compliance

- Each task independently executable ✅
- No hardcoded secrets ✅
- Mock providers for offline testing ✅
- Security-first design ✅

---

## Documentation

| Document | Purpose |
|----------|---------|
| [ARCHITECTURE.md](ARCHITECTURE.md) | System architecture & module responsibilities |
| [ROADMAP.md](ROADMAP.md) | Engineering roadmap & milestones |
| [SECURITY.md](SECURITY.md) | Security controls & threat model |
| [VERIFICATION.md](VERIFICATION.md) | Test & verification procedures |
| [AGENTS.md](AGENTS.md) | Agent instructions for AI-assisted development |

---

## Private Learning Programme

Personal study materials are maintained in a **separate repository**:
- **Repository:** `Datheon_GenAI_Personal_Study` (private)
- **Location:** `~/DEVELOPMENT/PROJECTS/DATHEON/Datheon_GenAI_Personal_Study`
- **Scope:** Theory, mathematics, Jupyter labs, interview questions, independent challenges
- **Status tracking:** All competencies initially `NOT STARTED` / `NOT ASSESSED`

---

## Expenditure Tracking

| Item | Cost | Status |
|------|------|--------|
| Anaconda | K0 | Existing |
| Python packages (PyPI) | K0 | Free tiers |
| Google Gemini API | K0 | Free tier |
| GitHub | K0 | Free tier |
| Vercel (future) | K0 | Free tier |
| **Total** | **K0** | **Compliant** |

---

## License

MIT License — see [LICENSE](LICENSE) for details.

---

## Contact

**Ivwananji Silungwe**  
BSc Computer Science, Mulungushi University  
ivwananji2027@gmail.com  
GitHub: [@ivwananjisilungwe](https://github.com/ivwananjisilungwe)

---

*Built for Datheon Python + Generative AI & LangChain Internship (DT-2026-LAFBC)*