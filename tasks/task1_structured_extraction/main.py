"""Task 1 CLI: Structured LLM Prompt Pipeline & JSON Extractor.

Usage:
    python -m tasks.task1_structured_extraction --type invoice \\
        --input examples/invoices/invoice_001.txt --provider mock
    python -m tasks.task1_structured_extraction --type resume \\
        --input examples/resumes/resume_001.txt --provider mock \\
        --output outputs/resume_001.json
    python -m tasks.task1_structured_extraction --type invoice \\
        --input examples/invoices/invoice_001.txt --provider gemini

Exit codes: 0 = valid extraction, 2 = extraction ran but validation failed
(result JSON still printed), 1 = usage/runtime/provider error (no traceback
in normal failures; secrets redacted).
"""

import argparse
import asyncio
import sys

from datheon.providers.base import ProviderError
from datheon.providers.mock import SCENARIOS
from datheon.security.secrets import redact_text
from datheon.services import ExtractionConfig, create_extraction_service


def build_parser() -> argparse.ArgumentParser:
    """Build the argument parser."""
    parser = argparse.ArgumentParser(
        prog="python -m tasks.task1_structured_extraction",
        description="Task 1: Structured LLM Prompt Pipeline & JSON Extractor",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python -m tasks.task1_structured_extraction --type invoice --input examples/invoices/invoice_001.txt --provider mock
  python -m tasks.task1_structured_extraction --type resume --input examples/resumes/resume_001.txt --provider mock --output outputs/resume_001.json
  python -m tasks.task1_structured_extraction --type invoice --input examples/invoices/invoice_001.txt --provider gemini

Providers:
  mock    Deterministic offline mock (labelled; --mock-scenario simulates failures)
  gemini  Google Gemini via google-genai (needs GEMINI_API_KEY in .env; K0 free tier)
  openai  OpenAI (needs OPENAI_API_KEY; not used for paid calls in this internship)
  nvidia  NVIDIA Nemotron via integrate.api.nvidia.com (needs NVIDIA_API_KEY in .env)

Exit codes: 0 valid | 2 validation failed | 1 error
        """,
    )
    parser.add_argument("--type", choices=["invoice", "resume"], required=True, help="Document type")
    parser.add_argument("--input", required=True, help="Input file path (or direct text with --text)")
    parser.add_argument("--text", action="store_true", help="Treat --input as direct text, not a path")
    parser.add_argument("--provider", choices=["mock", "gemini", "openai", "nvidia"], default="mock", help="LLM provider (default: mock)")
    parser.add_argument("--model", help="Model override (default: Settings model for the provider)")
    parser.add_argument("--strategy", choices=["zero_shot", "few_shot"], default="few_shot", help="Prompt strategy (default: few_shot)")
    parser.add_argument("--max-retries", type=int, default=3, help="Bounded retry attempts, 0-5 (default: 3)")
    parser.add_argument("--max-repairs", type=int, default=1, help="Bounded repair attempts, 0-2 (default: 1)")
    parser.add_argument("--mock-scenario", choices=sorted(SCENARIOS), default="valid", help="Mock failure scenario (mock provider only)")
    parser.add_argument("--output", "-o", help="Write result JSON to this file (inside PERMITTED_DIRS)")
    parser.add_argument("--quiet", action="store_true", help="Suppress progress lines on stderr")
    return parser


async def run_extraction(args: argparse.Namespace) -> int:
    """Run extraction; return a process exit code."""
    try:
        config = ExtractionConfig(
            document_type=args.type,
            provider=args.provider,
            model=args.model,
            prompt_strategy=args.strategy,
            max_retries=args.max_retries,
            max_repairs=args.max_repairs,
            mock_scenario=args.mock_scenario,
            output_path=args.output,
            input_source=args.input,
            is_file=not args.text,
        )
        service = create_extraction_service()
        result = await service.extract(config)
    except ProviderError as e:
        sys.stderr.write(f"Error: provider unavailable - {redact_text(str(e))}\n")
        return 1
    except (FileNotFoundError, PermissionError, ValueError, RuntimeError) as e:
        sys.stderr.write(f"Error: {redact_text(str(e))}\n")
        return 1
    except Exception as e:  # noqa: BLE001 - CLI must fail friendly, never traceback-first
        sys.stderr.write(f"Error: unexpected failure - {redact_text(str(e))}\n")
        return 1

    meta = result.metadata
    if not args.quiet:
        sys.stderr.write(
            f"[provider={meta.provider} model={meta.model} status={meta.validation_status} "
            f"duration_ms={meta.processing_duration_ms} retries={meta.retry_count}]\n"
        )
        for warning in meta.warnings:
            sys.stderr.write(f"WARNING: {redact_text(warning)}\n")
    print(result.model_dump_json(indent=2))  # noqa: T201 - CLI stdout is the interface
    return 0 if result.data is not None else 2


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    args = build_parser().parse_args(argv)
    return asyncio.run(run_extraction(args))


if __name__ == "__main__":
    sys.exit(main())
