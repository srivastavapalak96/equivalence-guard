"""Paired-JVM execution: invoke the same method on two classloaders and capture
``(returnValue, thrownException, sideEffectLog)`` for each."""

from .outcome_comparator import (
    OutcomeComparison,
    OutcomeVerdict,
    compare_outcomes,
)
from .test_case import InvocationCase, InvocationOutcome

__all__ = [
    "InvocationCase",
    "InvocationOutcome",
    "OutcomeComparison",
    "OutcomeVerdict",
    "compare_outcomes",
]
