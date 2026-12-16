"""Safe calculator tool.

Evaluates arithmetic via an AST whitelist — ``eval``/``exec`` are never used.
Only ``+ - * / ** %``, unary +/-, parentheses, and numeric literals allowed.
Function calls, names, attributes and imports are rejected.
"""

import ast
import operator
from typing import Any

from pydantic import BaseModel, Field

_ALLOWED_OPS: dict[Any, Any] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.Mod: operator.mod,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}


class CalculatorArgs(BaseModel):
    expression: str = Field(..., min_length=1, max_length=200)


def _eval_node(node: ast.AST) -> float:
    if isinstance(node, ast.Constant):
        if isinstance(node.value, bool) or not isinstance(node.value, (int, float)):
            raise TypeError("Only numeric literals are allowed")
        return float(node.value)
    if isinstance(node, ast.BinOp):
        op = _ALLOWED_OPS.get(type(node.op))
        if op is None:
            raise ValueError(f"Operator not allowed: {type(node.op).__name__}")
        return float(op(_eval_node(node.left), _eval_node(node.right)))
    if isinstance(node, ast.UnaryOp):
        op = _ALLOWED_OPS.get(type(node.op))
        if op is None:
            raise ValueError(f"Unary operator not allowed: {type(node.op).__name__}")
        return float(op(_eval_node(node.operand)))
    raise ValueError(f"Expression element not allowed: {type(node).__name__}")


def evaluate_expression(expression: str) -> float:
    """Safely evaluate an arithmetic expression. Raises ValueError if unsafe."""
    try:
        tree = ast.parse(expression, mode="eval")
    except SyntaxError as exc:
        raise ValueError(f"Invalid arithmetic expression: {expression!r}") from exc
    return _eval_node(tree.body)


def run_calculator(args: CalculatorArgs) -> float:
    return evaluate_expression(args.expression)
