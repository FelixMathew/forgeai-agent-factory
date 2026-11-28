"""Safe AST-based mathematical expression evaluator (no arbitrary code execution)."""

from __future__ import annotations

import ast
import math
import operator
import re
from typing import Any

_BIN_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}

_UNARY_OPS = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}

_SAFE_FUNCS = {
    "abs": abs,
    "round": round,
    "min": min,
    "max": max,
    "sum": sum,
    "ceil": math.ceil,
    "floor": math.floor,
    "sqrt": math.sqrt,
}


def _eval_node(node: ast.AST) -> float | int:
    if isinstance(node, ast.Expression):
        return _eval_node(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _BIN_OPS:
        left = _eval_node(node.left)
        right = _eval_node(node.right)
        if isinstance(node.op, ast.Pow):
            if abs(right) > 100 or (right > 0 and right * math.log10(max(2.0, abs(left))) > 50):
                raise ValueError("Exponent magnitude too large.")
        return _BIN_OPS[type(node.op)](left, right)
    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPS:
        return _UNARY_OPS[type(node.op)](_eval_node(node.operand))
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
        fn_name = node.func.id
        if fn_name not in _SAFE_FUNCS or node.keywords:
            raise ValueError(f"Function '{fn_name}' is not permitted.")
        args = [_eval_node(a) for a in node.args]
        if fn_name == "sum":
            return sum(args)
        return _SAFE_FUNCS[fn_name](*args)
    if isinstance(node, (ast.List, ast.Tuple)):
        raise ValueError("Use variadic arguments e.g. min(1, 2) or sum(1, 2).")
    raise ValueError(f"Unsupported expression construct: {type(node).__name__}")


def run_calculator(expression: str) -> dict[str, Any]:
    """Evaluate a safe arithmetic expression and return exact numeric output."""
    if not expression or not str(expression).strip():
        return {"ok": False, "error": "Empty expression."}

    cleaned = str(expression).strip()
    # Normalize currency/grouping commas like "1,250.50" and "$" signs
    cleaned = cleaned.replace("$", "").replace("€", "").replace("£", "")
    cleaned = re.sub(r"(?<=\d),(?=\d{3}\b)", "", cleaned)
    # Convert percentage literals like "15%" -> "(15/100)"
    cleaned = re.sub(r"(\d+(?:\.\d+)?)\s*%", r"(\1/100)", cleaned)

    try:
        tree = ast.parse(cleaned, mode="eval")
        val = _eval_node(tree)
        if isinstance(val, float):
            val = round(val, 6)
            if val.is_integer():
                val_clean: float | int = int(val)
            else:
                val_clean = val
        else:
            val_clean = val
        return {
            "ok": True,
            "expression": expression,
            "normalized_expression": cleaned,
            "result": val_clean,
        }
    except Exception as exc:
        return {"ok": False, "expression": expression, "error": str(exc)}
