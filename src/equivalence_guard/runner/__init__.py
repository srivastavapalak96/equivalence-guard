"""Paired-JVM execution: invoke the same method on two classloaders and capture
``(returnValue, thrownException, sideEffectLog)`` for each."""

from .outcome_comparator import (
    OutcomeComparison,
    OutcomeVerdict,
    compare_outcomes,
)
from .paired_runner import (
    HARNESS_JAR_DEFAULT,
    HarnessFailureError,
    HarnessNotBuiltError,
    PairedRunner,
)
from .test_case import InvocationCase, InvocationOutcome

__all__ = [
    "HARNESS_JAR_DEFAULT",
    "HarnessFailureError",
    "HarnessNotBuiltError",
    "InvocationCase",
    "InvocationOutcome",
    "OutcomeComparison",
    "OutcomeVerdict",
    "PairedRunner",
    "compare_outcomes",
]
