"""Emit a CI-friendly JSON report from a run's comparisons + summary.

The JSON format is what a GitHub Action posts back as a check; CI gating uses
``exit_code`` (0 = clean, 1 = needs review, 2 = blocked).
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass

from equivalence_guard.runner import OutcomeComparison

from .summary import RunSummary


@dataclass(frozen=True)
class JsonReport:
    """Top-level report payload."""

    summary: dict[str, object]
    cases: list[dict[str, object]]
    exit_code: int


def render_json_report(
    *,
    summary: RunSummary,
    comparisons: list[OutcomeComparison],
    block_on_undecided: bool = False,
) -> JsonReport:
    """Convert a summary + per-case comparisons into a serializable payload."""

    payload_summary = {
        "class_fqn": summary.class_fqn,
        "case_count": summary.case_count,
        "equivalent_count": summary.equivalent_count,
        "divergent_count": summary.divergent_count,
        "counts_by_verdict": dict(summary.counts_by_verdict),
        "is_clean": summary.is_clean,
    }
    payload_cases = [asdict(comparison) for comparison in comparisons]
    for case in payload_cases:
        verdict = case.get("verdict")
        if hasattr(verdict, "value"):
            case["verdict"] = verdict.value
    exit_code = _exit_code_for(summary, block_on_undecided=block_on_undecided)
    return JsonReport(summary=payload_summary, cases=payload_cases, exit_code=exit_code)


def _exit_code_for(summary: RunSummary, *, block_on_undecided: bool) -> int:
    if summary.divergent_count > 0:
        return 2
    if block_on_undecided and summary.counts_by_verdict.get("undecided", 0) > 0:
        return 1
    return 0


def report_to_json_string(report: JsonReport) -> str:
    """Serialize a :class:`JsonReport` as pretty-printed JSON text."""

    payload = {
        "summary": report.summary,
        "cases": report.cases,
        "exit_code": report.exit_code,
    }
    return json.dumps(payload, indent=2, sort_keys=True)
