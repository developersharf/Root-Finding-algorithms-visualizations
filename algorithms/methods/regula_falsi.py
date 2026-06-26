"""Regula Falsi (false position) — bisection meets interpolation."""

from __future__ import annotations

import math

from algorithms.base import (
    AlgorithmState,
    MethodRegistry,
    RootFindingMethod,
)
from algorithms.parser import ExpressionError, ParsedExpression


@MethodRegistry.register
class RegulaFalsiMethod(RootFindingMethod):
    name = "regula_falsi"
    required_inputs = ["a", "b"]
    bracketing = True
    convergence_order = 1.0
    description = (
        "Like Bisection, but instead of halving the bracket it draws a "
        "secant through (a, f(a)) and (b, f(b)) and uses that root as "
        "the new c. Converges faster than Bisection on well-behaved "
        "functions, but can stall when one endpoint sticks."
    )

    def validate_inputs(self, inputs):
        super().validate_inputs(inputs)
        a, b = inputs["a"], inputs["b"]
        if a >= b:
            raise ExpressionError("Regula Falsi requires a < b.")
        if not math.isfinite(a) or not math.isfinite(b):
            raise ExpressionError("Bounds must be finite numbers.")

    def initial_state(self, expression, initial, tolerance, max_iterations):
        a, b = float(initial["a"]), float(initial["b"])
        fa, fb = expression(a), expression(b)
        if fa * fb > 0:
            raise ExpressionError(
                "Regula Falsi requires f(a) and f(b) to have opposite signs "
                f"(got f(a)={fa:.4g}, f(b)={fb:.4g})."
            )

        state = AlgorithmState(
            method_name=self.name,
            expression=expression,
            tolerance=tolerance,
            max_iterations=max_iterations,
            extras={"a": a, "b": b, "fa": fa, "fb": fb},
        )
        return state

    def step(self, state):
        a = state.extras["a"]
        b = state.extras["b"]
        fa = state.extras["fa"]
        fb = state.extras["fb"]

        denom = fb - fa
        if denom == 0:
            raise ExpressionError("Degenerate bracket: f(a) == f(b).")
        c = (a * fb - b * fa) / denom
        if not math.isfinite(c):
            state.record(
                guess=c, f_at_guess=float("nan"), absolute_error=None,
                relative_error=None, extras={"a": a, "b": b, "c": c},
                status="diverged",
            )
            state.converged = False
            state.stop_reason = "diverged"
            return state

        fc = state.expression(c)
        state.iteration += 1

        prev_c = state.last.guess if state.last else None
        abs_err = abs(b - a) if prev_c is None else abs(c - prev_c)
        rel_err = abs_err / abs(c) if c != 0 else float("inf")

        record = state.record(
            guess=c, f_at_guess=fc, absolute_error=abs_err,
            relative_error=rel_err, extras={"a": a, "b": b, "c": c},
        )

        if fc == 0:
            record.converged = True
            record.status = "exact"
            state.converged = True
            state.stop_reason = "tolerance"
            state.final_error = 0.0
        elif fc * fa < 0:
            state.extras["b"] = c
            state.extras["fb"] = fc
        else:
            state.extras["a"] = c
            state.extras["fa"] = fc

        if not state.converged:
            state.final_error = abs(b - state.extras["a"])
        return state

    def is_converged(self, state):
        if not state.iterations:
            return False
        last = state.last
        if last and last.f_at_guess == 0:
            return True
        width = abs(state.extras["b"] - state.extras["a"])
        return width < state.tolerance