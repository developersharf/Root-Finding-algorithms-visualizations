"""Secant method — Newton-Raphson without needing the derivative."""

from __future__ import annotations

import math

from algorithms.base import (
    AlgorithmState,
    MethodRegistry,
    RootFindingMethod,
)
from algorithms.parser import ExpressionError, ParsedExpression


@MethodRegistry.register
class SecantMethod(RootFindingMethod):
    name = "secant"
    required_inputs = ["x0", "x1"]
    bracketing = False
    convergence_order = 1.618  # golden-ratio order
    description = (
        "Approximates the derivative with a secant line through the last two "
        "guesses. Super-linear (~1.618) convergence, no derivative needed."
    )

    def validate_inputs(self, inputs):
        super().validate_inputs(inputs)
        x0, x1 = inputs["x0"], inputs["x1"]
        if x0 == x1:
            raise ExpressionError("Secant requires two distinct initial guesses.")

    def initial_state(self, expression, initial, tolerance, max_iterations):
        x0, x1 = float(initial["x0"]), float(initial["x1"])
        state = AlgorithmState(
            method_name=self.name,
            expression=expression,
            tolerance=tolerance,
            max_iterations=max_iterations,
            extras={"x_prev": x0, "x": x1},
        )
        # Seed the iteration log with the two starting guesses so the table
        # shows them and the convergence plot has a real first point.
        fx0, fx1 = expression(x0), expression(x1)
        state.iteration = 1
        state.record(
            guess=x0, f_at_guess=fx0, absolute_error=None,
            relative_error=None, extras={"x_prev": x0, "x": x0},
        )
        state.iteration = 2
        abs_err = abs(x1 - x0)
        rel_err = abs_err / abs(x1) if x1 != 0 else float("inf")
        state.record(
            guess=x1, f_at_guess=fx1, absolute_error=abs_err,
            relative_error=rel_err, extras={"x_prev": x0, "x": x1},
        )
        state.final_error = abs_err
        return state

    def step(self, state):
        x_prev = state.extras["x_prev"]
        x = state.extras["x"]
        fx_prev = state.expression(x_prev)
        fx = state.expression(x)

        state.iteration += 1
        denom = fx - fx_prev
        if denom == 0 or not math.isfinite(denom):
            state.record(
                guess=x, f_at_guess=fx, absolute_error=None,
                relative_error=None,
                extras={"x_prev": x_prev, "x": x},
                status="flat_secant",
            )
            state.converged = False
            state.stop_reason = "error"
            return state

        x_new = x - fx * (x - x_prev) / denom
        if not math.isfinite(x_new):
            state.record(
                guess=x, f_at_guess=fx, absolute_error=None,
                relative_error=None,
                extras={"x_prev": x_prev, "x": x},
                status="diverged",
            )
            state.converged = False
            state.stop_reason = "diverged"
            return state

        abs_err = abs(x_new - x)
        rel_err = abs_err / abs(x_new) if x_new != 0 else float("inf")

        state.extras["x_prev"] = x
        state.extras["x"] = x_new
        state.final_error = abs_err

        state.record(
            guess=x_new,
            f_at_guess=state.expression(x_new),
            absolute_error=abs_err,
            relative_error=rel_err,
            extras={"x_prev": x, "x": x_new},
            converged=(abs_err < state.tolerance),
        )
        return state

    def is_converged(self, state):
        return (state.final_error is not None
                and state.final_error < state.tolerance)