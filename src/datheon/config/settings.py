"""Application settings loaded from environment variables."""

from functools import lru_cache
from pathlib import Path
from typing import Annotated, Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration.

    All settings can be overridden via environment variables or .env file.
    See .env.example for all available options.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # =========================================================================
    # LLM Provider Configuration
    # =========================================================================
    LLM_PROVIDER: Literal["gemini", "openai", "nvidia", "mock"] = Field(
        default="gemini",
        description="Primary LLM provider: gemini, openai, nvidia, or mock (for testing)",
    )

    GEMINI_API_KEY: str = Field(default="", description="Google Gemini API key")
    GEMINI_MODEL: str = Field(default="gemini-1.5-flash", description="Gemini model name")

    OPENAI_API_KEY: str = Field(default="", description="OpenAI API key")
    OPENAI_MODEL: str = Field(default="gpt-4o-mini", description="OpenAI model name")

    NVIDIA_API_KEY: str = Field(default="", description="NVIDIA API key")
    NVIDIA_MODEL: str = Field(default="stepfun-ai/step-5-preview", description="NVIDIA model name")

    # =========================================================================
    # Optional Enhanced Tools
    # =========================================================================
    TAVILY_API_KEY: str = Field(default="", description="Tavily API key for web search")

    # =========================================================================
    # Vector Database Configuration
    # =========================================================================
    CHROMA_PERSIST_DIR: str = Field(default="./chroma_db", description="ChromaDB persistence directory")
    FAISS_INDEX_DIR: str = Field(default="./faiss_index", description="FAISS index directory")
    EMBEDDING_MODEL: str = Field(default="all-MiniLM-L6-v2", description="Sentence-transformers embedding model")

    # =========================================================================
    # Application Configuration
    # =========================================================================
    STREAMLIT_SERVER_PORT: int = Field(default=8501, description="Streamlit server port")
    STREAMLIT_SERVER_ADDRESS: str = Field(default="localhost", description="Streamlit server address")

    FASTAPI_HOST: str = Field(default="0.0.0.0", description="FastAPI host")
    FASTAPI_PORT: int = Field(default=8000, description="FastAPI port")

    # =========================================================================
    # Security & Limits
    # =========================================================================
    MAX_UPLOAD_SIZE: int = Field(default=10_485_760, description="Max upload size in bytes (10MB)")
    MAX_AGENT_ITERATIONS: int = Field(default=10, description="Max agent loop iterations")
    API_TIMEOUT: int = Field(default=60, description="API request timeout in seconds")
    RATE_LIMIT_RPM: int = Field(default=60, description="Rate limit: requests per minute")
    DAILY_TOKEN_LIMIT: int = Field(default=1_000_000, description="Daily token budget")

    ALLOWED_EXTENSIONS: Annotated[set[str], NoDecode] = Field(
        default={".pdf", ".txt", ".md"}, description="Allowed file extensions"
    )
    PERMITTED_DIRS: Annotated[list[Path], NoDecode] = Field(
        default=[
            Path("./sample_documents"),
            Path("./data"),
            Path("./examples"),
            Path("./outputs"),
        ],
        description="Permitted base directories for file access",
    )

    # =========================================================================
    # Development
    # =========================================================================
    LOG_LEVEL: str = Field(default="INFO", description="Logging level")
    DEBUG: bool = Field(default=False, description="Debug mode")

    # =========================================================================
    # Validators (mode="before": env values arrive as comma-separated strings)
    # =========================================================================
    @field_validator("ALLOWED_EXTENSIONS", mode="before")
    @classmethod
    def parse_allowed_extensions(cls, v: object) -> set[str]:
        if isinstance(v, str):
            return {ext.strip().lower() for ext in v.split(",") if ext.strip()}
        if isinstance(v, (set, list, tuple)):
            return {str(ext).strip().lower() for ext in v}
        return v  # type: ignore[return-value]

    @field_validator("PERMITTED_DIRS", mode="before")
    @classmethod
    def parse_permitted_dirs(cls, v: object) -> list[Path]:
        if isinstance(v, str):
            return [Path(d.strip()).resolve() for d in v.split(",") if d.strip()]
        if isinstance(v, (list, tuple)):
            return [Path(str(d)).resolve() for d in v]
        return v  # type: ignore[return-value]

    @field_validator("MAX_AGENT_ITERATIONS")
    @classmethod
    def validate_max_iterations(cls, v: int) -> int:
        if v < 1 or v > 100:
            raise ValueError("MAX_AGENT_ITERATIONS must be between 1 and 100")
        return v

    @field_validator("MAX_UPLOAD_SIZE")
    @classmethod
    def validate_max_upload(cls, v: int) -> int:
        if v <= 0:
            raise ValueError("MAX_UPLOAD_SIZE must be positive")
        return v

    # =========================================================================
    # Computed Properties
    # =========================================================================
    @property
    def has_gemini_key(self) -> bool:
        return bool(self.GEMINI_API_KEY and self.GEMINI_API_KEY != "your-gemini-key-here")

    @property
    def has_openai_key(self) -> bool:
        return bool(self.OPENAI_API_KEY and self.OPENAI_API_KEY != "your-openai-key-here")

    @property
    def has_nvidia_key(self) -> bool:
        return bool(self.NVIDIA_API_KEY and self.NVIDIA_API_KEY != "your-nvidia-key-here")

    @property
    def has_live_provider(self) -> bool:
        if self.LLM_PROVIDER == "gemini":
            return self.has_gemini_key
        if self.LLM_PROVIDER == "openai":
            return self.has_openai_key
        if self.LLM_PROVIDER == "nvidia":
            return self.has_nvidia_key
        return False  # mock provider

    @property
    def chroma_path(self) -> Path:
        return Path(self.CHROMA_PERSIST_DIR).resolve()

    @property
    def faiss_path(self) -> Path:
        return Path(self.FAISS_INDEX_DIR).resolve()


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
