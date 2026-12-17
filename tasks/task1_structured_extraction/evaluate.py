"""Task 1 evaluation CLI (reproducible, mock/genuine strictly separated).

Examples:
    python -m tasks.task1_structured_extraction.evaluate --provider mock
    python -m tasks.task1_structured_extraction.evaluate --provider mock --mock-oracle
    python -m tasks.task1_structured_extraction.evaluate --provider gemini --strategy both

Exit codes: 0 = run completed and recorded, 2 = genuine provider unavailable
for every document (e.g. no API key) or invalid argument combination.
"""

import argparse
import sys
from pathlib import Path

from datheon.config.settings import Settings
from datheon.evaluation.runner import run_evaluation, write_report
from datheon.providers.mock import SCENARIOS
from datheon.security.secrets import redact_text

REPO_ROOT = Path(__file__).resolve().parents[2]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m tasks.task1_structured_extraction.evaluate",
        description="Task 1 evaluation runner (mock / mock-oracle / genuine)",
    )
    parser.add_argument("--provider", choices=["mock", "gemini", "openai"], default="mock")
    parser.add_argument(
        "--strategy",
        choices=["zero_shot", "few_shot", "both"],
        default="few_shot",
        help="Prompt strategy to evaluate (both = zero-shot and few-shot)",
    )
    parser.add_argument("--mock-oracle", action="store_true", help="Feed ground truth to the mock (plumbing upper bound only)")
    parser.add_argument("--mock-scenario", choices=sorted(SCENARIOS), default="valid")
    parser.add_argument("--limit", type=int, default=None, help="Only evaluate the first N manifest documents")
    parser.add_argument("--dataset", default=str(REPO_ROOT / "evaluation"), help="Dataset directory")
    parser.add_argument("--output", default=None, help="Report JSON path (default under evaluation/)")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.mock_oracle and args.provider != "mock":
        sys.stderr.write("Error: --mock-oracle is only valid with --provider mock\n")
        return 2
    strategies = ("zero_shot", "few_shot") if args.strategy == "both" else (args.strategy,)
    mode = "mock_oracle" if args.mock_oracle else ("mock" if args.provider == "mock" else "genuine")
    output = Path(args.output) if args.output else (
        Path(args.dataset) / f"results-{mode}-{args.strategy}.json"
    )
    try:
        env_file = REPO_ROOT / ".env"
        settings = Settings(_env_file=str(env_file)) if env_file.exists() else None
        report = run_evaluation(
            dataset_dir=args.dataset,
            provider=args.provider,
            strategies=strategies,
            mock_oracle=args.mock_oracle,
            mock_scenario=args.mock_scenario,
            limit=args.limit,
            settings=settings,
        )
    except Exception as e:  # noqa: BLE001 - friendly CLI failure
        sys.stderr.write(f"Error: evaluation failed - {redact_text(str(e))}\n")
        return 2

    write_report(report, output)
    all_unavailable = True
    for strategy, section in report["strategies"].items():
        agg = section["aggregate"]
        docs = section["documents"]
        if any(d["stage"] != "provider_unavailable" for d in docs):
            all_unavailable = False
        print(  # noqa: T201 - CLI stdout is the interface
            f"[{strategy}] docs={agg['n_docs']} parse={agg['parse_success_rate']:.3f} "
            f"validation={agg['validation_success_rate']:.3f} exact={agg['exact_match_rate']:.3f} "
            f"P={agg['precision']:.3f} R={agg['recall']:.3f} F1={agg['f1']:.3f} "
            f"hallucinated_rate={agg['hallucinated_field_rate']:.3f} "
            f"monetary={agg['monetary_consistency_rate']} mean_latency_ms={agg['mean_latency_ms']}"
        )
    print(f"mode={report['mode']} report_written={output}")  # noqa: T201
    if mode == "genuine" and all_unavailable and report["n_docs_requested"]:
        sys.stderr.write(
            "Error: genuine provider unavailable for every document "
            "(add a free-tier key to .env and verify the model in AI Studio).\n"
        )
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
