from equivalence_guard.reporting import render_html_report, summarize
from equivalence_guard.runner import OutcomeComparison, OutcomeVerdict


def _comp(verdict: OutcomeVerdict, case_id: str = "x#0", summary: str = "t") -> OutcomeComparison:
    return OutcomeComparison(case_id=case_id, verdict=verdict, summary=summary)


def test_html_includes_class_name_and_case_count() -> None:
    comparisons = [_comp(OutcomeVerdict.EQUIVALENT)]
    summary = summarize(class_fqn="com.example.Foo", comparisons=comparisons)
    rendered = render_html_report(summary=summary, comparisons=comparisons)
    assert "<!doctype html>" in rendered
    assert "com.example.Foo" in rendered
    assert "1 cases" in rendered


def test_html_renders_tiles_for_each_bucket() -> None:
    comparisons = [
        _comp(OutcomeVerdict.EQUIVALENT, "a#0"),
        _comp(OutcomeVerdict.DIVERGENT_RETURN, "b#0"),
        _comp(OutcomeVerdict.DIVERGENT_SIDE_EFFECT, "c#0"),
        _comp(OutcomeVerdict.UNDECIDED, "d#0"),
    ]
    summary = summarize(class_fqn="x.Y", comparisons=comparisons)
    rendered = render_html_report(summary=summary, comparisons=comparisons)
    # Equivalent count tile reads 1; divergent tile rolls up the two
    # divergent_* buckets to 2; undecided tile reads 1.
    assert 'class="tile equiv"' in rendered
    assert 'class="tile divergent"' in rendered
    assert 'class="tile undecided"' in rendered


def test_html_per_case_rows() -> None:
    comparisons = [
        _comp(OutcomeVerdict.DIVERGENT_RETURN, "add#0", "before=7, after=8"),
    ]
    summary = summarize(class_fqn="x.Y", comparisons=comparisons)
    rendered = render_html_report(summary=summary, comparisons=comparisons)
    assert "add#0" in rendered
    assert "divergent_return" in rendered
    assert "before=7, after=8" in rendered


def test_html_escapes_user_strings() -> None:
    comparisons = [
        _comp(
            OutcomeVerdict.DIVERGENT_RETURN,
            "<script>alert('xss')</script>",
            "before=<bad>, after=<worse>",
        ),
    ]
    summary = summarize(
        class_fqn="<dangerous>", comparisons=comparisons
    )
    rendered = render_html_report(summary=summary, comparisons=comparisons)
    assert "<script>alert" not in rendered
    assert "&lt;script&gt;" in rendered
    assert "&lt;dangerous&gt;" in rendered


def test_html_handles_empty_run() -> None:
    summary = summarize(class_fqn="x.Y", comparisons=[])
    rendered = render_html_report(summary=summary, comparisons=[])
    assert "0 cases" in rendered
    # Total tile should still render with 0.
    assert "Total" in rendered
