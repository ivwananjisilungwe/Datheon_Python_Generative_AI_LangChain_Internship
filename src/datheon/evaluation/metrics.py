"""Field-level evaluation metrics for Task 1 extraction (Phase 11).

Documented matching rules (denominators are explicit):

- Both ground truth and prediction are flattened to dotted scalar paths
  (``line_items.0.unit_price``). ``list[str]`` fields compare as sets.
- Money-like fields compare numerically (``20.0`` == ``"20.00"``);
  strings compare stripped; dates compare as ISO strings.
- TP: ground-truth field present with equal predicted value.
  FN: ground-truth field absent or unequal in the prediction.
  FP: predicted field not in ground truth, or present-but-unequal.
- Precision = TP/(TP+FP), Recall = TP/(TP+FN), F1 = harmonic mean
  (micro-aggregated over all documents unless per-document values asked).
- Missing-field correctness: ground-truth ``null`` fields predicted ``null``.
- Hallucinated-field rate: predicted fields absent from ground truth
  divided by total predicted fields.
- Document exact match: every ground-truth field matches and no
  hallucinated fields exist.
"""

import contextlib
from decimal import Decimal, InvalidOperation

_MONEY_KEYS = {"subtotal", "tax", "discount", "total", "unit_price", "amount", "price"}


def _normalize(value, key: str):
    """Normalize a scalar for comparison (money handled numerically)."""
    result = value
    if isinstance(value, bool) or value is None:
        result = value
    elif isinstance(value, (Decimal, int, float)) and key in _MONEY_KEYS:
        result = str(Decimal(str(value)).quantize(Decimal("0.01")))
    elif isinstance(value, str):
        result = value.strip()
        if key in _MONEY_KEYS:
            with contextlib.suppress(InvalidOperation):
                result = str(Decimal(result).quantize(Decimal("0.01")))
    elif hasattr(value, "isoformat"):  # date/datetime
        result = value.isoformat()
    elif not isinstance(value, (int, float, Decimal)):
        result = str(value)
    return result


def flatten(data: dict, prefix: str = "") -> dict[str, object]:
    """Flatten a nested extraction dict to dotted scalar paths."""
    flat: dict[str, object] = {}
    for key, value in data.items():
        path = f"{prefix}.{key}" if prefix else key
        if isinstance(value, dict):
            flat.update(flatten(value, path))
        elif isinstance(value, list):
            if value and all(isinstance(v, str) for v in value):
                flat[path] = frozenset(_normalize(v, key) for v in value)
            else:
                for index, item in enumerate(value):
                    if isinstance(item, dict):
                        flat.update(flatten(item, f"{path}.{index}"))
                    else:
                        flat[f"{path}.{index}"] = _normalize(item, key)
                if not value:
                    flat[path] = frozenset()
        else:
            flat[path] = _normalize(value, key)
    return flat


def compare_fields(ground_truth: dict, predicted: dict | None) -> dict:
    """Compare one document pair; return TP/FP/FN and derived rates."""
    gt = flatten(ground_truth)
    pred = flatten(predicted) if predicted else {}
    tp = sum(1 for k, v in gt.items() if k in pred and pred[k] == v)
    fn = len(gt) - tp
    hallucinated = sum(1 for k in pred if k not in gt)
    unequal = sum(1 for k in gt if k in pred and pred[k] != gt[k])
    fp = hallucinated + unequal
    gt_nulls = [k for k, v in gt.items() if v is None]
    nulls_correct = sum(1 for k in gt_nulls if pred.get(k) is None and k in pred)
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0
    return {
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "hallucinated_fields": hallucinated,
        "pred_fields": len(pred),
        "gt_fields": len(gt),
        "precision": round(precision, 6),
        "recall": round(recall, 6),
        "f1": round(f1, 6),
        "exact_match": fn == 0 and hallucinated == 0 and bool(gt),
        "gt_null_fields": len(gt_nulls),
        "gt_null_correct": nulls_correct,
        "missing_field_correctness": round(nulls_correct / len(gt_nulls), 6) if gt_nulls else None,
        "hallucinated_field_rate": round(hallucinated / len(pred), 6) if pred else 0.0,
    }


def aggregate(doc_results: list[dict]) -> dict:
    """Micro-aggregate per-document field metrics + rates over a doc set."""
    tp = sum(d["tp"] for d in doc_results)
    fp = sum(d["fp"] for d in doc_results)
    fn = sum(d["fn"] for d in doc_results)
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0
    n = len(doc_results)
    latencies = sorted(d.get("latency_ms", 0) for d in doc_results)
    p95 = latencies[min(len(latencies) - 1, int(0.95 * len(latencies)))] if latencies else 0
    null_total = sum(d["gt_null_fields"] for d in doc_results)
    null_correct = sum(d["gt_null_correct"] for d in doc_results)
    pred_fields = sum(d["pred_fields"] for d in doc_results)
    hallucinated = sum(d["hallucinated_fields"] for d in doc_results)
    invoices = [d for d in doc_results if d.get("doc_type") == "invoice" and d.get("has_prediction")]
    monetary_ok = sum(1 for d in invoices if d.get("monetary_consistent"))
    return {
        "n_docs": n,
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "precision": round(precision, 6),
        "recall": round(recall, 6),
        "f1": round(f1, 6),
        "exact_match_rate": round(sum(1 for d in doc_results if d["exact_match"]) / n, 6) if n else 0.0,
        "parse_success_rate": round(sum(1 for d in doc_results if d.get("parse_ok")) / n, 6) if n else 0.0,
        "validation_success_rate": round(sum(1 for d in doc_results if d.get("validation_ok")) / n, 6) if n else 0.0,
        "failure_rate": round(sum(1 for d in doc_results if not d.get("validation_ok")) / n, 6) if n else 0.0,
        "missing_field_correctness": round(null_correct / null_total, 6) if null_total else None,
        "hallucinated_field_rate": round(hallucinated / pred_fields, 6) if pred_fields else 0.0,
        "monetary_consistency_rate": round(monetary_ok / len(invoices), 6) if invoices else None,
        "monetary_consistency_denominator": len(invoices),
        "mean_latency_ms": round(sum(latencies) / len(latencies), 2) if latencies else 0.0,
        "p95_latency_ms": p95,
        "mean_retries": round(sum(d.get("retries", 0) for d in doc_results) / n, 4) if n else 0.0,
    }
