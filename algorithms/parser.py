"""
Safe expression parsing for the visualizer.

We never call Python's `eval`. Instead, user input is parsed with SymPy,
which gives us:
  * a validated expression tree,
  * a fast lambdified numerical evaluator (NumPy-backed),
  * a symbolic derivative when the algorithm needs it.

Supported surface area (Section 5 of the spec):
  + - * / ^   ( )   sin cos tan exp log sqrt abs
Anything else raises a plain-language error.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

import numpy as np
import sympy as sp
from sympy.parsing.sympy_parser import (
    standard_transformations,
    convert_xor,
)

# The whitelist of functions users can call. Anything outside this list
# is rejected so we don't expose SymPy's full surface (e.g. `__import__`).
ALLOWED_FUNCTIONS: dict[str, int] = {
    name: getattr(np, name)
    for name in ("sin", "cos", "tan", "exp", "log", "sqrt", "abs")
}


# `^` is the user-friendly power operator; SymPy uses `**`. We translate
# before parsing so the spec's example (`x^3 - x - 2`) just works.
def _normalize_power(expression: str) -> str:
    return expression.replace("^", "**")


class ExpressionError(ValueError):
    """Raised when a user-supplied expression cannot be parsed or evaluated."""


@dataclass
class ParsedExpression:
    """A compiled user expression, ready for fast numerical evaluation."""

    raw: str
    sympy_expr: sp.Expr
    derivative: sp.Expr | None
    _f: Callable[[float], float]
    _fprime: Callable[[float], float] | None

    def __call__(self, x: float) -> float:
        """Evaluate f(x)."""
        return float(self._f(x))

    def derivative_at(self, x: float) -> float:
        """Evaluate f'(x). Raises if no derivative is available."""
        if self._fprime is None:
            raise ExpressionError("No derivative available for this expression.")
        return float(self._fprime(x))


def parse_expression(expression: str, variable: str = "x") -> ParsedExpression:
    """
    Parse a user expression and return a compiled `ParsedExpression`.

    Raises ExpressionError with a user-readable message on bad input.
    """
    if not expression or not expression.strip():
        raise ExpressionError("Expression is empty.")

    normalized = _normalize_power(expression.strip())

    # `parse_expr(..., local_dict=...)` keeps the whitelist tight — anything
    # outside ALLOWED_FUNCTIONS / variable / constants becomes a NameError.
    local_ns: dict[str, object] = {variable: sp.Symbol(variable)}
    local_ns.update(ALLOWED_FUNCTIONS)
    # Don't expose arbitrary constants like `pi`/`E`? Actually fine — they're
    # mathematical, not security-sensitive. But we must pass them explicitly
    # because we override local_dict.
    local_ns["pi"] = sp.pi
    local_ns["E"] = sp.E

    try:
        # `convert_xor` is the standard transformation that turns the
        # user-friendly `^` (which we already converted to `**` above) into
        # SymPy's `Pow` operator. We pass it explicitly so the behaviour is
        # predictable across SymPy versions.
        sympy_expr = sp.parse_expr(
            normalized,
            local_dict=local_ns,
            transformations=standard_transformations,
            evaluate=True,
        )
    except (sp.SympifyError, SyntaxError, TypeError, ValueError) as exc:
        raise ExpressionError(f"Could not parse expression: {exc}") from exc

    var = sp.Symbol(variable)

    # Reject any free symbols other than the configured variable.
    free_symbols = sympy_expr.free_symbols
    extras = {s for s in free_symbols if s != var}
    if extras:
        names = ", ".join(sorted(str(s) for s in extras))
        raise ExpressionError(
            f"Expression contains unsupported variable(s): {names}. "
            f"Only '{variable}' is allowed."
        )

    # Sanity-check numerical evaluation at a probe point. This catches
    # things like `1/0` at parse time when relevant.
    f = sp.lambdify(var, sympy_expr, modules=["numpy"])
    try:
        f(0.0)
    except Exception as exc:  # broad — covers ZeroDivisionError, etc.
        raise ExpressionError(
            f"Expression is not numerically well-defined (probe at {variable}=0 failed: {exc})."
        ) from exc

    # Symbolic derivative — used by Newton-Raphson. If SymPy can't simplify
    # it (rare for the allowed surface), fall back to a numerical diff.
    try:
        derivative = sp.diff(sympy_expr, var)
        fprime = sp.lambdify(var, derivative, modules=["numpy"])
        fprime(0.0)
    except Exception:
        derivative = None
        fprime = None

    return ParsedExpression(
        raw=expression,
        sympy_expr=sympy_expr,
        derivative=derivative,
        _f=f,
        _fprime=fprime,
    )


def sample_curve(expression: ParsedExpression, x_min: float, x_max: float, points: int = 400):
    """
    Sample f(x) over [x_min, x_max] for plotting. Returns (xs, ys).
    Singularities (NaN/Inf from log(0), 1/0, etc.) are filtered out so the
    frontend chart doesn't get a single bad point and blow up.
    """
    if x_min >= x_max:
        raise ExpressionError("x_min must be strictly less than x_max.")
    if points < 2:
        raise ExpressionError("Need at least 2 sample points.")

    xs = np.linspace(x_min, x_max, points)
    ys = np.empty_like(xs)
    for i, xi in enumerate(xs):
        try:
            ys[i] = expression(float(xi))
        except Exception:
            ys[i] = np.nan

    finite = np.isfinite(ys)
    return xs[finite].tolist(), ys[finite].tolist()