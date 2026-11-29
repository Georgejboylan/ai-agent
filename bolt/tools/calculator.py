"""Safe calculator tool.

Evaluates arithmetic expressions using Python's ``ast`` module so
that arbitrary code can never run.  Supported: ``+ - * / // % **``,
parentheses, unary minus, and a small set of maths functions.
"""

from __future__ import annotations

import ast
import math
import operator

_BINOPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}

_UNOPS = {
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}

_FUNCS = {
    "sqrt": math.sqrt,
    "abs": abs,
    "round": round,
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "log": math.log,
    "exp": math.exp,
    "floor": math.floor,
    "ceil": math.ceil,
}

_CONSTANTS = {"pi": math.pi, "e": math.e}


class CalculatorError(ValueError):
    """Raised when an expression cannot be evaluated safely."""


def _eval(node: ast.AST) -> float:
    if isinstance(node, ast.Expression):
        return _eval(node.body)
    if isinstance(node, ast.Constant):
        if isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
            return float(node.value)
        raise CalculatorError(f"unsupported value: {node.value!r}")
    if isinstance(node, ast.Num):  # Python < 3.8 fallback
        return float(node.n)
    if isinstance(node, ast.BinOp):
        func = _BINOPS.get(type(node.op))
        if func is None:
            raise CalculatorError(f"unsupported operator: {type(node.op).__name__}")
        return func(_eval(node.left), _eval(node.right))
    if isinstance(node, ast.UnaryOp):
        func = _UNOPS.get(type(node.op))
        if func is None:
            raise CalculatorError(f"unsupported operator: {type(node.op).__name__}")
        return func(_eval(node.operand))
    if isinstance(node, ast.Call):
        if not isinstance(node.func, ast.Name) or node.func.id not in _FUNCS:
            raise CalculatorError("only simple maths functions are allowed")
        if node.keywords or len(node.args) > 2:
            raise CalculatorError("too many arguments")
        return _FUNCS[node.func.id](*[_eval(a) for a in node.args])
    if isinstance(node, ast.Name):
        if node.id in _CONSTANTS:
            return _CONSTANTS[node.id]
        raise CalculatorError(f"unknown name: {node.id}")
    raise CalculatorError(f"unsupported expression: {type(node).__name__}")


def calculate(expression: str) -> float:
    """Evaluate *expression* and return the numeric result.

    Raises :class:`CalculatorError` for bad input and
    ``ZeroDivisionError`` for division by zero.
    """
    if not expression or not expression.strip():
        raise CalculatorError("give me something to calculate, e.g. calc 2 + 2")
    try:
        tree = ast.parse(expression.strip(), mode="eval")
    except SyntaxError as exc:
        raise CalculatorError(f"I couldn't read that sum: {exc.msg}") from exc
    result = _eval(tree)
    if isinstance(result, float) and result.is_integer():
        return result
    return result


def format_result(expression: str, result: float) -> str:
    """Format a calculation nicely, dropping a trailing ``.0``."""
    if isinstance(result, float) and result.is_integer():
        shown = str(int(result))
    else:
        shown = f"{result:.6g}"
    return f"{expression.strip()} = {shown}"
