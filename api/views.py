"""DRF views exposing the algorithm engine to the frontend."""

from __future__ import annotations

from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from algorithms.base import MethodRegistry
from algorithms.parser import (
    ExpressionError,
    parse_expression,
    sample_curve,
)
from api.serializers import (
    MethodSummarySerializer,
    ParseRequestSerializer,
    SampleRequestSerializer,
    SolveRequestSerializer,
    StepRequestSerializer,
)


def _error(message: str, http_status=status.HTTP_400_BAD_REQUEST):
    return Response({"error": message}, status=http_status)


def _state_to_payload(state):
    """Serialize an AlgorithmState to a JSON-safe dict for the frontend."""
    last = state.last
    return {
        "method": state.method_name,
        "iteration": state.iteration,
        "converged": state.converged,
        "stop_reason": state.stop_reason,
        "final_error": state.final_error,
        "current": {
            "guess": last.guess if last else None,
            "f_at_guess": last.f_at_guess if last else None,
            "extras": last.extras if last else {},
        } if last else None,
        "iterations": [
            {
                "iteration": r.iteration,
                "guess": r.guess,
                "f_at_guess": r.f_at_guess,
                "absolute_error": r.absolute_error,
                "relative_error": r.relative_error,
                "extras": r.extras,
                "converged": r.converged,
                "status": r.status,
            }
            for r in state.iterations
        ],
        "tolerance": state.tolerance,
        "max_iterations": state.max_iterations,
    }


@api_view(["GET"])
def list_methods(_request):
    """List every algorithm registered in the system."""
    methods = MethodRegistry.all()
    data = MethodSummarySerializer(
        [
            {
                "name": m.name,
                "required_inputs": m.required_inputs,
                "bracketing": m.bracketing,
                "convergence_order": m.convergence_order,
                "description": m.description,
            }
            for m in methods
        ],
        many=True,
    ).data
    return Response({"methods": data})


@api_view(["POST"])
def parse_expression_view(request):
    """Validate a user expression and return its SymPy form + derivative."""
    serializer = ParseRequestSerializer(data=request.data)
    if not serializer.is_valid():
        return _error(serializer.errors)
    try:
        parsed = parse_expression(serializer.validated_data["expression"])
    except ExpressionError as exc:
        return _error(str(exc))
    return Response({
        "raw": parsed.raw,
        "sympy": str(parsed.sympy_expr),
        "derivative": str(parsed.derivative) if parsed.derivative is not None else None,
    })


@api_view(["POST"])
def sample_curve_view(request):
    """Return x/y samples for plotting a function curve."""
    serializer = SampleRequestSerializer(data=request.data)
    if not serializer.is_valid():
        return _error(serializer.errors)
    data = serializer.validated_data
    try:
        parsed = parse_expression(data["expression"])
        xs, ys = sample_curve(parsed, data["x_min"], data["x_max"], data["points"])
    except ExpressionError as exc:
        return _error(str(exc))
    return Response({"x": xs, "y": ys})


def _run_or_step(request, run_to_completion: bool):
    """Shared core for /solve/ and /step/ — they only differ in the last call."""
    serializer = SolveRequestSerializer(data=request.data)
    if not serializer.is_valid():
        return _error(serializer.errors)
    data = serializer.validated_data

    try:
        method = MethodRegistry.get(data["method"])
        parsed = parse_expression(data["expression"])
        method.validate_inputs(data["inputs"])
        state = method.initial_state(
            parsed,
            data["inputs"],
            data["tolerance"],
            data["max_iterations"],
        )
        if run_to_completion:
            method.run(state)
        else:
            if state.converged or state.iteration >= state.max_iterations:
                # Already done — return the existing state as-is.
                pass
            else:
                method.step(state)
    except ExpressionError as exc:
        return _error(str(exc))

    return Response(_state_to_payload(state))


@api_view(["POST"])
def solve_view(request):
    """Run a method to completion (tolerance or max iterations)."""
    return _run_or_step(request, run_to_completion=True)


@api_view(["POST"])
def step_view(request):
    """Advance a method by exactly one iteration (for the Step / Pause controls)."""
    return _run_or_step(request, run_to_completion=False)