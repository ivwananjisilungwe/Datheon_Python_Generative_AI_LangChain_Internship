"""Genuine LangChain prompt construction + clearly labelled fallback.

When ``langchain-core`` is installed, prompts are built with a real
``ChatPromptTemplate`` (system + human messages). When it is not, a plain
Python fallback builds identical text and labels itself
``fallback-python`` — it is never presented as LangChain.

Static template text contains JSON braces, so it is brace-escaped
(``{`` -> ``{{``) before handing it to LangChain; only ``{document}`` is a
real template variable.
"""

import importlib.util

from datheon.prompts.templates import (
    PromptBundle,
    PromptStrategy,
    build_prompt_text,
    system_instruction,
    user_static,
)

__all__ = [
    "FallbackPromptBuilder",
    "LangChainPromptBuilder",
    "get_prompt_bundle",
    "langchain_available",
]


def langchain_available() -> bool:
    """True when langchain-core is importable in this environment."""
    return importlib.util.find_spec("langchain_core") is not None


def _escape(template_text: str) -> str:
    return template_text.replace("{", "{{").replace("}", "}}")


class LangChainPromptBuilder:
    """Builds prompts with a genuine LangChain ``ChatPromptTemplate``."""

    engine = "langchain"

    def build(
        self,
        document_type: str,
        document_text: str,
        strategy: PromptStrategy = "few_shot",
        include_schema: bool = True,
    ) -> PromptBundle:
        from langchain_core.prompts import ChatPromptTemplate  # noqa: PLC0415  (lazy, optional dep)

        template = ChatPromptTemplate.from_messages(
            [
                ("system", _escape(system_instruction(document_type))),
                (
                    "human",
                    _escape(user_static(document_type, strategy, include_schema))
                    + "{document}\n<<<END DOCUMENT>>>",
                ),
            ]
        )
        messages = template.format_messages(document=document_text)
        role_labels = {"system": "SYSTEM", "human": "USER", "user": "USER", "ai": "ASSISTANT"}
        text = "\n\n".join(
            f"{role_labels.get(m.type, m.type.upper())}:\n{m.content}" for m in messages
        )
        return PromptBundle(
            text=text,
            document_type=document_type,
            strategy=strategy,
            engine=self.engine,
        )


class FallbackPromptBuilder:
    """Plain-Python prompt builder (NOT LangChain) used when the dep is absent."""

    engine = "fallback-python"

    def build(
        self,
        document_type: str,
        document_text: str,
        strategy: PromptStrategy = "few_shot",
        include_schema: bool = True,
    ) -> PromptBundle:
        return PromptBundle(
            text=build_prompt_text(document_type, document_text, strategy, include_schema),
            document_type=document_type,
            strategy=strategy,
            engine=self.engine,
        )


def get_prompt_bundle(
    document_type: str,
    document_text: str,
    strategy: PromptStrategy = "few_shot",
    include_schema: bool = True,
) -> PromptBundle:
    """Build a prompt with LangChain when available, else the labelled fallback."""
    builder = LangChainPromptBuilder() if langchain_available() else FallbackPromptBuilder()
    return builder.build(document_type, document_text, strategy, include_schema)
