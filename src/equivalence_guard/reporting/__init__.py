"""Report rendering for equivalence-guard runs."""

from .json_report import JsonReport, render_json_report
from .summary import RunSummary, summarize

__all__ = [
    "JsonReport",
    "RunSummary",
    "render_json_report",
    "summarize",
]
