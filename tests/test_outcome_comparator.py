import pytest

from equivalence_guard.runner import (
    InvocationOutcome,
    OutcomeVerdict,
    compare_outcomes,
)


def _outcome(
    *,
    return_value: object = None,
    threw: str | None = None,
    threw_message: str | None = None,
    side_effects: tuple[str, ...] = (),
) -> InvocationOutcome:
    return InvocationOutcome(
        case_id="case-1",
        return_value=return_value,
        threw_exception_fqn=threw,
        threw_exception_message=threw_message,
        side_effect_log=side_effects,
    )


def test_identical_returns_are_equivalent() -> None:
    a = _outcome(return_value=42)
    b = _outcome(return_value=42)
    assert compare_outcomes(before=a, after=b).verdict is OutcomeVerdict.EQUIVALENT


def test_different_returns_diverge() -> None:
    result = compare_outcomes(
        before=_outcome(return_value=42),
        after=_outcome(return_value=43),
    )
    assert result.verdict is OutcomeVerdict.DIVERGENT_RETURN
    assert "42" in result.summary and "43" in result.summary


def test_one_threw_one_did_not_diverge() -> None:
    result = compare_outcomes(
        before=_outcome(threw="java.lang.IllegalArgumentException"),
        after=_outcome(return_value=0),
    )
    assert result.verdict is OutcomeVerdict.DIVERGENT_EXCEPTION


def test_both_threw_same_type_is_equivalent() -> None:
    result = compare_outcomes(
        before=_outcome(threw="java.lang.IllegalStateException"),
        after=_outcome(threw="java.lang.IllegalStateException"),
    )
    assert result.is_equivalent


def test_both_threw_different_types_diverges() -> None:
    result = compare_outcomes(
        before=_outcome(threw="java.lang.IllegalStateException"),
        after=_outcome(threw="java.lang.NullPointerException"),
    )
    assert result.verdict is OutcomeVerdict.DIVERGENT_EXCEPTION


def test_side_effect_order_matters_by_default() -> None:
    result = compare_outcomes(
        before=_outcome(side_effects=("write:a", "write:b")),
        after=_outcome(side_effects=("write:b", "write:a")),
    )
    assert result.verdict is OutcomeVerdict.DIVERGENT_SIDE_EFFECT


def test_side_effect_order_can_be_relaxed() -> None:
    result = compare_outcomes(
        before=_outcome(side_effects=("write:a", "write:b")),
        after=_outcome(side_effects=("write:b", "write:a")),
        side_effect_order_sensitive=False,
    )
    assert result.is_equivalent


def test_nan_returns_treated_as_equal() -> None:
    nan = float("nan")
    result = compare_outcomes(
        before=_outcome(return_value=nan),
        after=_outcome(return_value=nan),
    )
    assert result.is_equivalent


def test_mismatched_case_ids_raise() -> None:
    a = _outcome(return_value=1)
    b = InvocationOutcome(
        case_id="other",
        return_value=1,
    )
    with pytest.raises(ValueError):
        compare_outcomes(before=a, after=b)
