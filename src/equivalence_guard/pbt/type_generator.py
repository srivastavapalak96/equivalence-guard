"""Map JVM type descriptors to deterministic random-input strategies.

Given a JVM descriptor like ``(IJLjava/lang/String;)V``, produce a deterministic
sequence of argument tuples for a configured ``case_count``. Determinism is
seeded so two runs against the same ``(descriptor, seed, case_count)`` produce
byte-identical outputs -- a precondition for replay-style equivalence checks.
"""

from __future__ import annotations

import random
import string
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any


class GeneratorError(RuntimeError):
    """Raised when no strategy matches a JVM descriptor."""


@dataclass(frozen=True)
class Strategy:
    """A named strategy that produces a single random value for a descriptor."""

    descriptor: str
    sample: Callable[[random.Random], Any]


def strategy_for_descriptor(descriptor: str) -> Strategy:
    """Return a deterministic strategy for the given single-argument descriptor."""

    if descriptor == "I":
        return Strategy(descriptor, lambda rng: rng.randint(-10_000, 10_000))
    if descriptor == "J":
        return Strategy(descriptor, lambda rng: rng.randint(-10_000_000, 10_000_000))
    if descriptor == "S":
        return Strategy(descriptor, lambda rng: rng.randint(-32_768, 32_767))
    if descriptor == "B":
        return Strategy(descriptor, lambda rng: rng.randint(-128, 127))
    if descriptor == "Z":
        return Strategy(descriptor, lambda rng: rng.choice([True, False]))
    if descriptor == "C":
        return Strategy(descriptor, lambda rng: rng.choice(string.ascii_letters))
    if descriptor == "F":
        return Strategy(descriptor, lambda rng: rng.uniform(-1_000.0, 1_000.0))
    if descriptor == "D":
        return Strategy(descriptor, lambda rng: rng.uniform(-1_000_000.0, 1_000_000.0))
    if descriptor == "Ljava/lang/String;":
        return Strategy(descriptor, _string_sample)
    if descriptor == "[I":
        return Strategy(descriptor, _int_array_sample)
    if descriptor == "[D":
        return Strategy(descriptor, _double_array_sample)
    if descriptor.startswith("L"):
        # Object types we don't have constructors for: use null until callers
        # opt into the LLM-assisted path.
        return Strategy(descriptor, lambda rng: None)
    raise GeneratorError(f"No strategy registered for descriptor: {descriptor!r}")


def generate_arguments(
    *,
    parameter_descriptors: tuple[str, ...],
    seed: int,
    case_count: int,
) -> tuple[tuple[Any, ...], ...]:
    """Produce ``case_count`` argument tuples deterministically from ``seed``."""

    if case_count <= 0:
        raise GeneratorError(f"case_count must be positive, got {case_count}")
    rng = random.Random(seed)
    strategies = [strategy_for_descriptor(d) for d in parameter_descriptors]
    cases: list[tuple[Any, ...]] = []
    for _ in range(case_count):
        cases.append(tuple(strategy.sample(rng) for strategy in strategies))
    return tuple(cases)


def _string_sample(rng: random.Random) -> str:
    length = rng.randint(0, 24)
    return "".join(rng.choice(string.ascii_letters + string.digits) for _ in range(length))


def _int_array_sample(rng: random.Random) -> list[int]:
    length = rng.randint(0, 8)
    return [rng.randint(-1_000, 1_000) for _ in range(length)]


def _double_array_sample(rng: random.Random) -> list[float]:
    length = rng.randint(0, 8)
    return [rng.uniform(-1_000.0, 1_000.0) for _ in range(length)]
