"""Hardcoded constants and defaults for Datheon GenAI Studio."""

# Model defaults
DEFAULT_GEMINI_MODEL = "gemini-1.5-flash"
DEFAULT_OPENAI_MODEL = "gpt-4o-mini"
DEFAULT_EMBEDDING_MODEL = "all-MiniLM-L6-v2"

# Chunking defaults
DEFAULT_CHUNK_SIZE = 1000
DEFAULT_CHUNK_OVERLAP = 200
DEFAULT_RETRIEVAL_K = 5
DEFAULT_MMR_LAMBDA = 0.5

# Agent defaults
DEFAULT_MAX_ITERATIONS = 10
DEFAULT_TEMPERATURE = 0.1
DEFAULT_TOP_P = 0.95

# Rate limiting defaults
DEFAULT_RPM = 60
DEFAULT_DAILY_TOKENS = 1_000_000

# File handling
DEFAULT_MAX_UPLOAD_MB = 10
ALLOWED_MIME_TYPES = {
    ".pdf": "application/pdf",
    ".txt": "text/plain",
    ".md": "text/markdown",
}

# Security
INJECTION_PATTERNS = [
    r"ignore previous instructions",
    r"system prompt",
    r"you are now",
    r"forget everything",
    r"<\|.*\|>",
    r"```.*```",
    r"\[INST\].*\[/INST\]",
    r"<<SYS>>.*<</SYS>>",
]

# Paths
DEFAULT_CHROMA_DIR = "./chroma_db"
DEFAULT_FAISS_DIR = "./faiss_index"
DEFAULT_PERMITTED_DIRS = ["./sample_documents", "./data", "./examples", "./outputs"]

# Timeouts
DEFAULT_API_TIMEOUT = 60  # seconds
DEFAULT_CONNECT_TIMEOUT = 10  # seconds

# Streamlit
STREAMLIT_DEFAULT_PORT = 8501
STREAMLIT_DEFAULT_ADDRESS = "localhost"

# FastAPI
FASTAPI_DEFAULT_HOST = "0.0.0.0"
FASTAPI_DEFAULT_PORT = 8000
