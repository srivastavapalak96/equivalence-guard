"""Compare two :class:`InvocationOutcome` instances and classify the result."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Any

from .test_case import InvocationOutcome


class OutcomeVerdict(StrEnum):
    EQUIVALENT = "equivalent"
    DIVERGENT_RETURN = "divergent_return"
    DIVERGENT_EXCEPTION = "divergent_exception"
    DIVERGENT_SIDE_EFFECT = "divergent_side_effect"
    UNDECIDED = "undecided"


@dataclass(frozen=True)
class OutcomeComparison:
    case_id: str
    verdict: OutcomeVerdict
    summary: str

    @property
    def is_equivalent(self) -> bool:
        return self.verdict is OutcomeVerdict.EQUIVALENT


def compare_outcomes(
    *,
    before: InvocationOutcome,
    after: InvocationOutcome,
    side_effect_order_sensitive: bool = True,
) -> OutcomeComparison:
    """Return the comparison verdict for one invocation case."""

    if before.case_id != after.case_id:
        raise ValueError(
            f"compare_outcomes called on mismatched case ids: "
            f"{before.case_id!r} vs {after.case_id!r}"
        )

    exception_verdict = _compare_exceptions(before=before, after=after)
    if exception_verdict is not None:
        return OutcomeComparison(
            case_id=before.case_id,
            verdict=OutcomeVerdict.DIVERGENT_EXCEPTION,
            summary=exception_verdict,
        )

    if not _values_equal(before.return_value, after.return_value):
        return OutcomeComparison(
            case_id=before.case_id,
            verdict=OutcomeVerdict.DIVERGENT_RETURN,
            summary=(
                f"return value: before={before.return_value!r}, "
                f"after={after.return_value!r}"
            ),
        )

    if not _side_effects_equal(
        before.side_effect_log,
        after.side_effect_log,
        order_sensitive=side_effect_order_sensitive,
    ):
        return OutcomeComparison(
            case_id=before.case_id,
            verdict=OutcomeVerdict.DIVERGENT_SIDE_EFFECT,
            summary=(
                f"side-effect log differs: "
                f"before={before.side_effect_log}, after={after.side_effect_log}"
            ),
        )

    return OutcomeComparison(
        case_id=before.case_id,
        verdict=OutcomeVerdict.EQUIVALENT,
        summary="all observable signals match",
    )


# --- internals --------------------------------------------------------------


def _compare_exceptions(
    *, before: InvocationOutcome, after: InvocationOutcome
) -> str | None:
    if before.threw and after.threw:
        if before.threw_exception_fqn != after.threw_exception_fqn:
            return (
                f"both threw, but different types: "
                f"before={before.threw_exception_fqn}, after={after.threw_exception_fqn}"
            )
        return None
    if before.threw and not after.threw:
        return f"before threw {before.threw_exception_fqn}; after returned normally"
    if after.threw and not before.threw:
        return f"after threw {after.threw_exception_fqn}; before returned normally"
    return None


def _values_equal(left: Any, right: Any) -> bool:
    if isinstance(left, float) and isinstance(right, float):
        if left != left and right != right:  # both NaN
            return True
        return bool(left == right)
    return bool(left == right)


def _side_effects_equal(
    left: tuple[str, ...],
    right: tuple[str, ...],
    *,
    order_sensitive: bool,
) -> bool:
    if order_sensitive:
        return left == right
    return sorted(left) == sorted(right)
