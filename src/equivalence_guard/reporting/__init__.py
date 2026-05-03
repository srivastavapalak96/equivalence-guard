"""Report rendering for equivalence-guard runs."""

from .html_report import render_html_report
from .json_report import JsonReport, render_json_report
from .summary import RunSummary, summarize

__all__ = [
    "JsonReport",
    "RunSummary",
    "render_html_report",
    "render_json_report",
    "summarize",
]
