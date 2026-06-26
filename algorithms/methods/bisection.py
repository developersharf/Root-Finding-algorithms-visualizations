"""Bisection method — slow but rock-solid, halving the bracket each step."""

from __future__ import annotations

import math

from algorithms.base import (
    AlgorithmState,
    MethodRegistry,
    RootFindingMethod,
)
from algorithms.parser import ExpressionError, ParsedExpression


@MethodRegistry.register
class BisectionMethod(RootFindingMethod):
    name = "bisection"
    required_inputs = ["a", "b"]
    bracketing = True
    convergence_order = 1.0
    description = (
        "Repeatedly halves an interval [a, b] where f(a) and f(b) have "
        "opposite signs. Guaranteed to converge for continuous functions, "
        "but only linearly."
    )

    def validate_inputs(self, inputs):
        super().validate_inputs(inputs)
        a, b = inputs["a"], inputs["b"]
        if a >= b:
            raise ExpressionError("Bisection requires a < b.")
        if not math.isfinite(a) or not math.isfinite(b):
            raise ExpressionError("Bounds must be finite numbers.")

    def initial_state(self, expression, initial, tolerance, max_iterations):
        a, b = float(initial["a"]), float(initial["b"])
        fa, fb = expression(a), expression(b)
        if fa == 0:
            state = AlgorithmState(
                method_name=self.name,
                expression=expression,
                tolerance=tolerance,
                max_iterations=max_iterations,
            )
            state.iteration = 1
            state.iterations.append(
                state.record(
                    guess=a, f_at_guess=fa, absolute_error=0.0,
                    relative_error=0.0,
                    extras={"a": a, "b": b, "c": a},
                    converged=True, status="exact",
                )
            )
            state.converged = True
            state.stop_reason = "tolerance"
            state.final_error = 0.0
            return state
        if fb == 0:
            state = AlgorithmState(
                method_name=self.name,
                expression=expression,
                tolerance=tolerance,
                max_iterations=max_iterations,
            )
            state.iteration = 1
            state.iterations.append(
                state.record(
                    guess=b, f_at_guess=fb, absolute_error=0.0,
                    relative_error=0.0,
                    extras={"a": a, "b": b, "c": b},
                    converged=True, status="exact",
                )
            )
            state.converged = True
            state.stop_reason = "tolerance"
            state.final_error = 0.0
            return state
        if fa * fb > 0:
            raise ExpressionError(
                "Bisection requires f(a) and f(b) to have opposite signs "
                f"(got f(a)={fa:.4g}, f(b)={fb:.4g})."
            )

        state = AlgorithmState(
            method_name=self.name,
            expression=expression,
            tolerance=tolerance,
            max_iterations=max_iterations,
            extras={"a": a, "b": b},
        )
        return state

    def step(self, state):
        a = state.extras["a"]
        b = state.extras["b"]
        c = 0.5 * (a + b)
        fc = state.expression(c)

        state.iteration += 1
        prev_c = state.last.guess if state.last else None
        abs_err = abs(b - a)
        rel_err = abs_err / abs(c) if c != 0 else float("inf")

        record = state.record(
            guess=c,
            f_at_guess=fc,
            absolute_error=abs_err,
            relative_error=rel_err,
            extras={"a": a, "b": b, "c": c},
        )

        if fc == 0:
            record.converged = True
            record.status = "exact"
            state.converged = True
            state.stop_reason = "tolerance"
            state.final_error = 0.0
        elif fc * state.expression(a) < 0:
            state.extras["b"] = c
        else:
            state.extras["a"] = c

        if not state.converged and prev_c is not None:
            record.absolute_error = abs(c - prev_c)
            record.relative_error = (
                abs(c - prev_c) / abs(c) if c != 0 else float("inf")
            )
            state.final_error = record.absolute_error

        return state

    def is_converged(self, state):
        a = state.extras["a"]
        b = state.extras["b"]
        return (b - a) < state.tolerance