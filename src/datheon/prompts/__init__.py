"""Prompt templates (Task 1). Genuine LangChain builder + labelled fallback."""

from .langchain_prompts import (
    FallbackPromptBuilder,
    LangChainPromptBuilder,
    get_prompt_bundle,
    langchain_available,
)
from .templates import (
    PROMPT_VERSION,
    PromptBundle,
    get_prompt_template,
    invoice_prompt,
    resume_prompt,
)

__all__ = [
    "PROMPT_VERSION",
    "FallbackPromptBuilder",
    "LangChainPromptBuilder",
    "PromptBundle",
    "get_prompt_bundle",
    "get_prompt_template",
    "invoice_prompt",
    "langchain_available",
    "resume_prompt",
]
