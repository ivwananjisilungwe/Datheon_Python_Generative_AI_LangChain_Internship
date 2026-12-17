"""Task 1 evaluation dataset/metrics/runner tests (offline)."""

import json
from pathlib import Path

import pytest

from datheon.evaluation.metrics import compare_fields
from datheon.evaluation.runner import run_evaluation
from datheon.schemas.invoice import Invoice
from datheon.schemas.resume import Resume

REPO = Path(__file__).resolve().parents[2]
DATASET = REPO / "evaluation"


@pytest.mark.unit
def test_compare_exact_and_money_numeric_equivalence():
    gt = {"supplier_name": "A", "total": "20.00", "tax": "0.00", "due_date": None}
    pred = {"supplier_name": "A", "total": 20.0, "tax": 0, "due_date": None}
    result = compare_fields(gt, pred)
    assert result["exact_match"] is True
    assert result["precision"] == 1.0 and result["recall"] == 1.0
    assert result["missing_field_correctness"] == 1.0


@pytest.mark.unit
def test_compare_missing_wrong_and_hallucinated():
    gt = {"supplier_name": "A", "total": "20.00"}
    pred = {"supplier_name": "B", "invented": "x"}
    result = compare_fields(gt, pred)
    assert result["tp"] == 0
    assert result["fn"] == 2
    assert result["fp"] == 2  # wrong supplier + hallucinated field-key
    assert result["hallucinated_fields"] == 1
    assert result["exact_match"] is False


@pytest.mark.unit
def test_dataset_integrity_and_held_out_separation():
    manifest = json.loads((DATASET / "manifest.json").read_text(encoding="utf-8"))
    invoices = [m for m in manifest if m["type"] == "invoice"]
    resumes = [m for m in manifest if m["type"] == "resume"]
    assert len(invoices) == 15 and len(resumes) == 15
    suppliers, names = set(), set()
    for entry in manifest:
        gt = json.loads((DATASET / entry["ground_truth"]).read_text(encoding="utf-8"))
        cls = Invoice if entry["type"] == "invoice" else Resume
        cls.model_validate(gt)  # every ground truth must be schema-valid
        assert (DATASET / entry["path"]).exists()
        if entry["type"] == "invoice":
            suppliers.add(gt["supplier_name"])
        else:
            names.add(gt["full_name"])
    # Few-shot prompt examples must never appear in the held-out dataset.
    assert not ({"ACME Ltd", "Bright Pens Ltd", "Kwacha Books"} & suppliers)
    assert not ({"John Doe", "Mary Banda"} & names)
    assert any("zmw" in m["tags"] for m in invoices)
    assert any("adversarial" in m["tags"] for m in invoices)
    assert any("adversarial" in m["tags"] for m in resumes)


@pytest.mark.unit
@pytest.mark.mock
def test_runner_mock_subset_structure():
    report = run_evaluation(dataset_dir=DATASET, provider="mock", limit=4)
    assert report["mode"] == "mock"
    agg = report["strategies"]["few_shot"]["aggregate"]
    assert agg["n_docs"] == 4
    assert agg["parse_success_rate"] == 1.0
    assert agg["validation_success_rate"] == 1.0


@pytest.mark.unit
@pytest.mark.mock
def test_runner_mock_oracle_exact_on_subset():
    report = run_evaluation(dataset_dir=DATASET, provider="mock", mock_oracle=True, limit=4)
    assert report["mode"] == "mock_oracle"
    agg = report["strategies"]["few_shot"]["aggregate"]
    assert agg["exact_match_rate"] == 1.0
    assert agg["f1"] == 1.0
