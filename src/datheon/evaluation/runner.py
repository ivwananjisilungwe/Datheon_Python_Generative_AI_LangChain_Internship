"""Reproducible Task 1 evaluation runner (Phase 11).

Modes are labelled honestly and never mixed:
- ``mock``: deterministic mock provider default payloads (plumbing check;
  field accuracy is expected to be low — it is NOT LLM quality evidence).
- ``mock_oracle``: mock provider fed ground-truth payloads (upper-bound
  plumbing check of parse/validate/export only).
- ``genuine``: live Gemini/OpenAI via the normal service (requires a real
  authorized key; without one every doc records ``provider_unavailable``).
"""

import json
from datetime import UTC, datetime
from pathlib import Path

from datheon.config.settings import Settings, get_settings
from datheon.providers.base import ProviderError
from datheon.security.secrets import redact_text
from datheon.services.extraction import ExtractionConfig, ExtractionService
from datheon.utils.json_parser import validate_invoice_consistency

from .metrics import aggregate, compare_fields


def _stage_for(result, exc: Exception | None) -> tuple[bool, bool, str]:
    """Classify one run as (parse_ok, validation_ok, stage)."""
    if exc is not None:
        return False, False, "provider_unavailable"
    if result is None or result.data is None:
        warnings = " ".join(result.metadata.warnings if result else [])
        if "parse error" in warnings:
            return False, False, "parse_failed"
        return True, False, "validation_failed"
    return True, True, "ok"


def run_evaluation(  # noqa: PLR0913 - explicit evaluation options
    *,
    dataset_dir: str | Path = "evaluation",
    provider: str = "mock",
    strategies: tuple[str, ...] = ("few_shot",),
    mock_oracle: bool = False,
    mock_scenario: str = "valid",
    limit: int | None = None,
    settings: Settings | None = None,
) -> dict:
    """Run extraction over the manifest dataset; return a report dict."""
    root = Path(dataset_dir).resolve()
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    if limit is not None:
        manifest = manifest[:limit]

    base = settings or get_settings()
    permitted = list(base.PERMITTED_DIRS) + [root]
    run_settings = base.model_copy(update={"PERMITTED_DIRS": permitted})
    service = ExtractionService(settings=run_settings)

    mode = "mock_oracle" if mock_oracle else ("mock" if provider == "mock" else "genuine")
    report: dict = {
        "mode": mode,
        "provider": provider,
        "mock_scenario": mock_scenario if provider == "mock" else None,
        "mock_oracle": mock_oracle,
        "n_docs_requested": len(manifest),
        "generated_at": datetime.now(UTC).isoformat(),
        "dataset_dir": str(root),
        "limitations": [],
        "strategies": {},
    }
    if mode == "mock":
        report["limitations"].append(
            "MOCK evaluation: deterministic canned payloads. Measures plumbing "
            "(parse/validate/export), NOT LLM extraction quality."
        )
    elif mode == "mock_oracle":
        report["limitations"].append(
            "MOCK ORACLE: mock provider was fed ground-truth payloads. Upper-bound "
            "plumbing check only; NOT evidence of extraction ability."
        )
    else:
        report["limitations"].append(
            "Genuine provider run. Verify the configured model is free-tier "
            "eligible in AI Studio/provider dashboard before interpreting cost."
        )

    for strategy in strategies:
        doc_results: list[dict] = []
        for entry in manifest:
            ground_truth = json.loads((root / entry["ground_truth"]).read_text(encoding="utf-8"))
            config = ExtractionConfig(
                document_type=entry["type"],
                provider=provider,
                prompt_strategy=strategy,  # type: ignore[arg-type]
                mock_scenario=mock_scenario,
                mock_canned=ground_truth if mock_oracle else None,
                input_source=str(root / entry["path"]),
                is_file=True,
            )
            result = None
            exc: Exception | None = None
            try:
                result = service.extract_sync(config)
            except Exception as e:  # noqa: BLE001 - per-doc isolation, recorded honestly
                exc = e
            parse_ok, validation_ok, stage = _stage_for(result, exc)
            predicted = (
                result.data.model_dump(mode="json")
                if result is not None and result.data is not None
                else None
            )
            metrics = compare_fields(ground_truth, predicted)
            monetary_consistent = None
            if entry["type"] == "invoice" and result is not None and result.data is not None:
                monetary_consistent = not validate_invoice_consistency(result.data)
            doc_results.append(
                {
                    "id": entry["id"],
                    "doc_type": entry["type"],
                    "tags": entry.get("tags", []),
                    "stage": stage,
                    "parse_ok": parse_ok,
                    "validation_ok": validation_ok,
                    "has_prediction": predicted is not None,
                    "monetary_consistent": monetary_consistent,
                    "latency_ms": result.metadata.processing_duration_ms if result else 0,
                    "retries": result.metadata.retry_count if result else 0,
                    "error": redact_text(str(exc))[:300] if exc else None,
                    **metrics,
                }
            )
        report["strategies"][strategy] = {
            "aggregate": aggregate(doc_results),
            "documents": doc_results,
        }
    if isinstance(exc, ProviderError) and mode == "genuine":
        report["limitations"].append(
            "Genuine provider unavailable for at least one document "
            "(missing key/SDK/model?): see per-document stage=provider_unavailable."
        )
    return report


def write_report(report: dict, output_path: str | Path) -> Path:
    """Write the machine-readable evaluation report JSON."""
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2, default=str) + "\n", encoding="utf-8")
    return path
