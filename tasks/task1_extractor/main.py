"""Task 1 CLI entry point.

Foundation smoke version: with --mock it runs the real prompt/schema path
against the deterministic mock provider and prints validated JSON.
Live extraction arrives in DATHEON-GENAI-01.

Usage:
    PYTHONPATH=src:. python -m tasks.task1_extractor.main --mock
"""

import argparse
import asyncio
import sys

from datheon.providers.factory import get_provider
from datheon.providers.mock import MockProvider

from .extractor import SAMPLE_INVOICE_TEXT, extract_invoice, mock_invoice_payload


async def _run(mock: bool) -> int:
    provider = get_provider(mock=mock)
    if isinstance(provider, MockProvider):
        provider.register_canned("Invoice", mock_invoice_payload())
    invoice = await extract_invoice(SAMPLE_INVOICE_TEXT, provider)
    print(invoice.model_dump_json(indent=2))  # noqa: T201
    print(f"[provider={provider.get_provider_name()} mock={getattr(provider, 'is_mock', False)}]")  # noqa: T201
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Task 1: structured JSON extractor (foundation)")
    parser.add_argument("--mock", action="store_true", help="Use deterministic mock provider")
    parser.add_argument("--input", default=None, help="Input text file (Phase 01)")
    args = parser.parse_args(argv)
    return asyncio.run(_run(mock=args.mock))


if __name__ == "__main__":
    sys.exit(main())
