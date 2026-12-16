# Security Policy — Datheon GenAI Studio

## Threat Model

| Threat | Likelihood | Impact | Mitigation |
|--------|------------|--------|------------|
| Prompt injection (direct) | High | High | Input validation, schema enforcement, mock isolation |
| Indirect prompt injection (docs) | Medium | High | Document sanitization, citation-only context |
| Path traversal | Medium | High | Path resolution against `PERMITTED_DIRS` |
| Arbitrary code execution | Low | Critical | No `eval`/`exec`; safe calculator AST |
| Unbounded agent loops | Medium | Medium | `MAX_AGENT_ITERATIONS` hard limit |
| API key leakage | Low | Critical | Env-only, gitignore, log redaction |
| Excessive API consumption | Medium | Medium | Rate limiting, token counting, budget alerts |
| Sensitive data in uploads | Medium | High | File type/size validation, no PII logging |
| Dependency vulnerabilities | Medium | Medium | Pinned versions, regular audit |

---

## Secret Management

### Loading
```python
# src/datheon/security/secrets.py
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    GEMINI_API_KEY: str = ""
    OPENAI_API_KEY: str = ""
    TAVILY_API_KEY: str = ""

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
```

### Rules
1. **Never** hardcode secrets in source code
2. **Never** commit `.env` — enforced by `.gitignore`
3. **Never** log full API keys — mask in logs (`sk-***`, `AIza***`)
4. **Never** pass secrets to frontend (Streamlit/Next.js)
5. **Always** validate presence at startup for live mode
6. **Always** use mock provider when keys absent (tests/CI)

---

## Prompt Injection Protection

### Direct Injection (User Input)
- All user inputs validated via Pydantic schemas
- Structured output schemas prevent open-ended generation
- Few-shot examples pinned in code, not user-controlled

### Indirect Injection (Document Content)
- Document content treated as **untrusted data**
- Retrieval returns **citations only** — never raw document text to LLM without grounding
- RAG prompt template: `"Answer using ONLY the provided context. Cite sources."`
- No document content injected into system prompts

### Detection Heuristics (defense in depth)
```python
# src/datheon/security/injection.py
INJECTION_PATTERNS = [
    r"ignore previous instructions",
    r"system prompt",
    r"you are now",
    r"forget everything",
    r"<\|.*\|>",  # Token markers
    r"```.*```",  # Code fence escape attempts
]

def detect_injection(text: str) -> bool:
    return any(re.search(p, text, re.IGNORECASE) for p in INJECTION_PATTERNS)
```

---

## Path Traversal Prevention

```python
# src/datheon/security/paths.py
from pathlib import Path

def resolve_safe_path(user_path: str, permitted_dirs: list[Path]) -> Path:
    requested = Path(user_path).resolve()
    for permitted in permitted_dirs:
        permitted_resolved = permitted.resolve()
        try:
            requested.relative_to(permitted_resolved)
            return requested
        except ValueError:
            continue
    raise PermissionError(f"Path {user_path} not within permitted directories")
```

### Rules
- File reader tool **only** accesses `PERMITTED_DIRS` (default: `./sample_documents,./data`)
- All paths resolved absolutely before access check
- Symlinks resolved — target must be within permitted
- No `..` traversal possible

---

## Safe Calculator (No Eval/Exec)

```python
# src/datheon/tools/calculator.py
import ast
import operator

ALLOWED_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}

def safe_eval(expression: str) -> float:
    node = ast.parse(expression, mode='eval')
    return _eval_node(node.body)

def _eval_node(node: ast.AST) -> float:
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.BinOp):
        left = _eval_node(node.left)
        right = _eval_node(node.right)
        return ALLOWED_OPERATORS[type(node.op)](left, right)
    if isinstance(node, ast.UnaryOp):
        operand = _eval_node(node.operand)
        return ALLOWED_OPERATORS[type(node.op)](operand)
    raise ValueError(f"Disallowed expression: {ast.dump(node)}")
```

- **No** `eval()`, `exec()`, `compile()`, `subprocess`
- **Only** basic arithmetic: `+ - * / ** ( )`
- **No** function calls, attribute access, imports

---

## Agent Loop Bounds

```python
# src/datheon/agents/base.py
MAX_ITERATIONS = 10  # From env: MAX_AGENT_ITERATIONS

class BaseAgent:
    async def run(self, task: str) -> AgentResult:
        for iteration in range(MAX_ITERATIONS):
            action = await self.plan(task)
            if action.is_final:
                return action.result
            observation = await self.execute_tool(action.tool, action.args)
            task = self.update_context(task, observation)
        raise AgentLoopError(f"Exceeded {MAX_ITERATIONS} iterations")
```

- Hard limit enforced at agent level
- Configurable via environment variable
- Clear error on limit exceeded

---

## Rate Limiting & Token Budget

```python
# src/datheon/security/limits.py
from token_bucket import TokenBucket

class RateLimiter:
    def __init__(self, rpm: int = 60):
        self.bucket = TokenBucket(rate=rpm/60, burst=rpm)

    async def acquire(self, tokens: int = 1):
        await self.bucket.take(tokens)

class TokenCounter:
    def __init__(self, daily_limit: int = 1_000_000):
        self.daily_limit = daily_limit
        self.used_today = 0

    def count_and_check(self, tokens: int) -> bool:
        if self.used_today + tokens > self.daily_limit:
            return False
        self.used_today += tokens
        return True
```

- Requests per minute: `RATE_LIMIT_RPM` (default 60)
- Daily token budget: `DAILY_TOKEN_LIMIT` (default 1M for Gemini free tier)
- Automatic backoff on 429 responses

---

## Upload Validation

```python
# src/datheon/security/limits.py
ALLOWED_EXTENSIONS = {'.pdf', '.txt', '.md'}
MAX_UPLOAD_SIZE = 10 * 1024 * 1024  # 10 MB

def validate_upload(filename: str, content: bytes) -> None:
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError(f"Disallowed extension: {ext}")
    if len(content) > MAX_UPLOAD_SIZE:
        raise ValueError(f"File too large: {len(content)} bytes")
```

---

## Log Redaction

```python
# src/datheon/utils/logging.py
import logging
import re

class RedactingFormatter(logging.Formatter):
    PATTERNS = [
        (re.compile(r'(sk-[a-zA-Z0-9]{32,})'), 'sk-***'),
        (re.compile(r'(AIza[a-zA-Z0-9_-]{35})'), 'AIza***'),
        (re.compile(r'(tvl_[a-zA-Z0-9_-]{32})'), 'tvl_**'),
    ]

    def format(self, record):
        msg = super().format(record)
        for pattern, replacement in self.PATTERNS:
            msg = pattern.sub(replacement, msg)
        return msg
```

---

## Test Security

- **Mock providers** — No live API calls in unit/integration tests
- **Live tests** marked `@pytest.mark.live` — Require explicit `pytest -m live` + env vars
- **CI** runs only `mock` tests — No secrets in CI environment

---

## Incident Response

1. **Key exposed** → Rotate immediately at provider dashboard
2. **Injection detected** → Block request, log alert, review pattern
3. **Rate limit hit** → Auto-backoff, alert if persistent
4. **Loop exceeded** → Return partial result with warning

---

## Compliance

- **No PII** stored in vector databases
- **No training data** sent to providers (Gemini/OpenAI opt-out respected)
- **Local-first** — All document processing on-device
- **Audit trail** — Structured logs for all external API calls