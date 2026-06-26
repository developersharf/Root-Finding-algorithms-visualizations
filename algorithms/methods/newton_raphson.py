"""Newton-Raphson method — quadratic convergence when started near a simple root."""

from __future__ import annotations

import math

from algorithms.base import (
    AlgorithmState,
    MethodRegistry,
    RootFindingMethod,
)
from algorithms.parser import ExpressionError, ParsedExpression


@MethodRegistry.register
class NewtonRaphsonMethod(RootFindingMethod):
    name = "newton_raphson"
    required_inputs = ["x0"]
    bracketing = False
    convergence_order = 2.0
    description = (
        "Iterates x_{n+1} = x_n - f(x_n)/f'(x_n). Quadratic convergence "
        "near a simple root, but can diverge or cycle for poor initial guesses."
    )

    def validate_inputs(self, inputs):
        super().validate_inputs(inputs)
        if not math.isfinite(inputs["x0"]):
            raise ExpressionError("Initial guess x0 must be finite.")

    def initial_state(self, expression, initial, tolerance, max_iterations):
        if expression.derivative_at is None and expression._fprime is None:
            raise ExpressionError(
                "Could not derive f'(x) symbolically for Newton-Raphson."
            )
        state = AlgorithmState(
            method_name=self.name,
            expression=expression,
            tolerance=tolerance,
            max_iterations=max_iterations,
            extras={"x": float(initial["x0"])},
        )
        return state

    def step(self, state):
        x = state.extras["x"]
        fx = state.expression(x)
        fpx = state.expression.derivative_at(x)

        state.iteration += 1

        if not math.isfinite(fx):
            state.record(
                guess=x, f_at_guess=fx, absolute_error=None,
                relative_error=None, extras={"x": x, "fprime": fpx},
                status="diverged",
            )
            state.converged = False
            state.stop_reason = "diverged"
            return state

        if not math.isfinite(fpx) or abs(fpx) < 1e-14:
            state.record(
                guess=x, f_at_guess=fx, absolute_error=None,
                relative_error=None,
                extras={"x": x, "fprime": fpx},
                status="zero_derivative",
            )
            state.converged = False
            state.stop_reason = "error"
            return state

        x_new = x - fx / fpx
        abs_err = abs(x_new - x)
        rel_err = abs_err / abs(x_new) if x_new != 0 else float("inf")

        state.extras["x"] = x_new
        state.final_error = abs_err

        state.record(
            guess=x_new,
            f_at_guess=state.expression(x_new),
            absolute_error=abs_err,
            relative_error=rel_err,
            extras={"x_prev": x, "x": x_new, "fprime": fpx},
            converged=(abs_err < state.tolerance),
        )
        return state

    def is_converged(self, state):
        if not state.iterations:
            return False
        return (state.final_error is not None
                and state.final_error < state.tolerance)