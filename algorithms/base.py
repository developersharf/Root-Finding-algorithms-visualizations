"""
Base classes and shared types for every root-finding method.

Per Section 11 of the spec:
  - `RootFindingMethod` is an abstract base — new algorithms subclass it.
  - `AlgorithmState` carries everything a step needs to know: the current
    guess(es), the running iteration log, and metadata the frontend
    needs for animation (e.g. the bracketing interval for Bisection).
  - `MethodRegistry` is the central place methods register themselves into.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

from algorithms.parser import ExpressionError, ParsedExpression


@dataclass
class IterationRecord:
    """One row of the iteration table the frontend renders."""

    iteration: int
    guess: float
    f_at_guess: float
    absolute_error: float | None
    relative_error: float | None
    extras: dict[str, Any] = field(default_factory=dict)
    converged: bool = False
    status: str = "in_progress"


@dataclass
class AlgorithmState:
    """Mutable state carried through successive `step()` calls."""

    method_name: str
    expression: ParsedExpression
    tolerance: float
    max_iterations: int
    iteration: int = 0
    iterations: list[IterationRecord] = field(default_factory=list)
    converged: bool = False
    stop_reason: str = "running"  # "tolerance" | "max_iterations" | "diverged" | "error"
    final_error: float | None = None
    extras: dict[str, Any] = field(default_factory=dict)

    @property
    def last(self) -> IterationRecord | None:
        return self.iterations[-1] if self.iterations else None

    def record(self, **kwargs: Any) -> IterationRecord:
        record = IterationRecord(iteration=self.iteration, **kwargs)
        self.iterations.append(record)
        return record


class RootFindingMethod(ABC):
    """Plug-in interface every root-finding algorithm implements."""

    #: Display name shown in the picker.
    name: str = ""
    #: Which inputs the frontend must collect from the user.
    required_inputs: list[str] = []
    #: Short human description used in the algorithm docs / UI.
    description: str = ""
    #: Approximate order of convergence (1, 1.618, 2, ...). None = unknown.
    convergence_order: float | None = None
    #: Whether the algorithm brackets a root (needs f(a)*f(b) < 0).
    bracketing: bool = False

    @abstractmethod
    def initial_state(self, expression: ParsedExpression, initial: dict[str, float],
                      tolerance: float, max_iterations: int) -> AlgorithmState:
        """Build the starting state for a new run."""

    @abstractmethod
    def step(self, state: AlgorithmState) -> AlgorithmState:
        """Advance the algorithm by one iteration."""

    @abstractmethod
    def is_converged(self, state: AlgorithmState) -> bool:
        """Whether the algorithm has met the tolerance criterion."""

    # -- shared helpers --------------------------------------------------
    def run(self, state: AlgorithmState) -> AlgorithmState:
        """Run the algorithm to completion (tolerance or max iterations)."""
        # Hard-stop reasons mean an individual step already declared the run
        # done (e.g. diverged, flat secant, hit an exact root).
        terminal_reasons = {"diverged", "error", "tolerance"}
        while (
            not state.converged
            and state.stop_reason not in terminal_reasons
            and state.iteration < state.max_iterations
        ):
            self.step(state)
            if self.is_converged(state):
                state.converged = True
                state.stop_reason = "tolerance"
                break
        if not state.converged and state.stop_reason == "running":
            state.stop_reason = "max_iterations"
        return state

    def validate_inputs(self, inputs: dict[str, float]) -> None:
        """Override in subclasses that need pre-flight checks
        (e.g. sign-change requirement for bracketing methods)."""
        missing = [name for name in self.required_inputs if name not in inputs]
        if missing:
            raise ExpressionError(
                f"{self.name} requires inputs: {', '.join(missing)}."
            )


# ----------------------------------------------------------------------
# Central registry. New algorithms call `MethodRegistry.register()` from
# their module, and `MethodRegistry.register_all()` wires every method
# listed in the `methods` package on app start-up.
# ----------------------------------------------------------------------


class MethodRegistry:
    _methods: dict[str, type[RootFindingMethod]] = {}

    @classmethod
    def register(cls, method_cls: type[RootFindingMethod]) -> type[RootFindingMethod]:
        if not method_cls.name:
            raise ValueError(f"{method_cls.__name__} must set a non-empty `name`.")
        cls._methods[method_cls.name] = method_cls
        return method_cls

    @classmethod
    def get(cls, name: str) -> RootFindingMethod:
        if name not in cls._methods:
            raise ExpressionError(
                f"Unknown method '{name}'. Available: "
                + ", ".join(sorted(cls._methods))
            )
        return cls._methods[name]()

    @classmethod
    def all(cls) -> list[RootFindingMethod]:
        return [factory() for factory in cls._methods.values()]

    @classmethod
    def names(cls) -> list[str]:
        return sorted(cls._methods)
