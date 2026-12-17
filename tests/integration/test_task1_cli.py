"""Task 1 CLI real-surface tests (subprocess, offline mock provider)."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]


def run_cli(*args):
    env = dict(os.environ)
    env["PYTHONPATH"] = f"{REPO / 'src'}:{REPO}"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return subprocess.run(
        [sys.executable, "-m", "tasks.task1_structured_extraction", *args],
        cwd=REPO,
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )


@pytest.mark.integration
@pytest.mark.mock
def test_cli_invoice_mock_exit0_and_json():
    proc = run_cli(
        "--type", "invoice",
        "--input", "examples/invoices/invoice_001.txt",
        "--provider", "mock",
    )
    assert proc.returncode == 0, proc.stderr
    payload = json.loads(proc.stdout)
    assert payload["document_type"] == "invoice"
    assert payload["metadata"]["provider"] == "mock"
    assert payload["data"]["invoice_number"]
    assert "provider=mock" in proc.stderr


@pytest.mark.integration
@pytest.mark.mock
def test_cli_malformed_scenario_exit2():
    proc = run_cli(
        "--type", "resume",
        "--input", "examples/resumes/resume_001.txt",
        "--provider", "mock",
        "--mock-scenario", "malformed_json",
        "--max-retries", "1",
        "--quiet",
    )
    assert proc.returncode == 2, proc.stderr
    payload = json.loads(proc.stdout)
    assert payload["data"] is None
    assert payload["metadata"]["validation_status"] == "invalid"


@pytest.mark.integration
def test_cli_missing_file_exit1_friendly():
    proc = run_cli(
        "--type", "invoice",
        "--input", "examples/invoices/does_not_exist.txt",
        "--provider", "mock",
    )
    assert proc.returncode == 1
    assert "Error:" in proc.stderr
    assert "Traceback" not in proc.stderr
