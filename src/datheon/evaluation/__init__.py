"""Task 1 evaluation: metrics + runner (mock and genuine kept separate)."""

from .metrics import aggregate, compare_fields, flatten
from .runner import run_evaluation, write_report

__all__ = ["aggregate", "compare_fields", "flatten", "run_evaluation", "write_report"]
