"""
Root-finding method implementations.

Importing each module triggers its `@MethodRegistry.register(...)` decorator,
so `register_all()` here is just an explicit "yes, load all of these".
"""

from __future__ import annotations

from algorithms.base import MethodRegistry


def register_all() -> None:
    # Import for side effects only — each module registers itself on import.
    from algorithms.methods import (  # noqa: F401
        bisection,
        newton_raphson,
        regula_falsi,
        secant,
    )


__all__ = ["register_all", "MethodRegistry"]
