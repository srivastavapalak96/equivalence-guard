import json

from equivalence_guard.reporting import render_json_report, summarize
from equivalence_guard.reporting.json_report import report_to_json_string
from equivalence_guard.runner import OutcomeComparison, OutcomeVerdict


def _comp(verdict: OutcomeVerdict, case_id: str = "x#0") -> OutcomeComparison:
    return OutcomeComparison(case_id=case_id, verdict=verdict, summary="t")


def test_summary_counts_buckets() -> None:
    summary = summarize(
        class_fqn="x.Y",
        comparisons=[
            _comp(OutcomeVerdict.EQUIVALENT, "a#0"),
            _comp(OutcomeVerdict.EQUIVALENT, "a#1"),
            _comp(OutcomeVerdict.DIVERGENT_RETURN, "b#0"),
        ],
    )
    assert summary.equivalent_count == 2
    assert summary.divergent_count == 1
    assert summary.is_clean is False
    assert summary.case_count == 3


def test_summary_clean_when_no_divergence() -> None:
    summary = summarize(
        class_fqn="x.Y",
        comparisons=[_comp(OutcomeVerdict.EQUIVALENT)],
    )
    assert summary.is_clean is True


def test_summary_empty_input_safe() -> None:
    summary = summarize(class_fqn="x.Y", comparisons=[])
    assert summary.case_count == 0
    assert summary.is_clean is True


def test_render_report_clean_run_exits_zero() -> None:
    summary = summarize(class_fqn="x.Y", comparisons=[_comp(OutcomeVerdict.EQUIVALENT)])
    report = render_json_report(
        summary=summary, comparisons=[_comp(OutcomeVerdict.EQUIVALENT)]
    )
    assert report.exit_code == 0


def test_render_report_divergent_run_exits_two() -> None:
    comparisons = [_comp(OutcomeVerdict.DIVERGENT_RETURN)]
    summary = summarize(class_fqn="x.Y", comparisons=comparisons)
    report = render_json_report(summary=summary, comparisons=comparisons)
    assert report.exit_code == 2


def test_render_report_undecided_block_flag() -> None:
    comparisons = [_comp(OutcomeVerdict.UNDECIDED)]
    summary = summarize(class_fqn="x.Y", comparisons=comparisons)
    permissive = render_json_report(summary=summary, comparisons=comparisons)
    strict = render_json_report(
        summary=summary, comparisons=comparisons, block_on_undecided=True
    )
    assert permissive.exit_code == 0
    assert strict.exit_code == 1


def test_json_string_round_trip() -> None:
    comparisons = [
        _comp(OutcomeVerdict.EQUIVALENT, "a#0"),
        _comp(OutcomeVerdict.DIVERGENT_RETURN, "b#0"),
    ]
    summary = summarize(class_fqn="x.Y", comparisons=comparisons)
    report = render_json_report(summary=summary, comparisons=comparisons)
    text = report_to_json_string(report)
    parsed = json.loads(text)
    assert parsed["summary"]["case_count"] == 2
    assert parsed["exit_code"] == 2
    assert {case["verdict"] for case in parsed["cases"]} == {
        "equivalent",
        "divergent_return",
    }
