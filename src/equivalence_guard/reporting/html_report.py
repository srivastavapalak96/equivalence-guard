"""Render a single-file static HTML report from a run's summary + comparisons.

The report is intentionally framework-free (no Jinja2, no React, no JS): one
``<style>`` block, a header, a verdict-count strip, and a per-case table.
Anyone can open the file in a browser without a local server, and the markup
fits in a code-review pane.
"""

from __future__ import annotations

import html
from collections.abc import Iterable

from equivalence_guard.runner import OutcomeComparison, OutcomeVerdict

from .summary import RunSummary


_STYLE = """
:root {
  --bg: #ffffff;
  --fg: #1a1a1a;
  --muted: #595959;
  --border: #e1e4e8;
  --equiv: #1f883d;
  --divergent: #d1242f;
  --undecided: #9a6700;
}
body { font: 14px/1.5 -apple-system, "Segoe UI", sans-serif;
       color: var(--fg); background: var(--bg); margin: 24px; }
h1 { margin: 0 0 4px; font-size: 20px; }
.meta { color: var(--muted); font-size: 12px; margin-bottom: 18px; }
.summary { display: flex; gap: 16px; margin-bottom: 18px; flex-wrap: wrap; }
.tile { border: 1px solid var(--border); border-radius: 6px;
        padding: 10px 14px; min-width: 140px; }
.tile .label { color: var(--muted); font-size: 11px;
               text-transform: uppercase; letter-spacing: 0.04em; }
.tile .value { font-size: 22px; font-weight: 600; margin-top: 2px; }
.tile.equiv .value { color: var(--equiv); }
.tile.divergent .value { color: var(--divergent); }
.tile.undecided .value { color: var(--undecided); }
table { width: 100%; border-collapse: collapse;
        border: 1px solid var(--border); border-radius: 6px; overflow: hidden; }
th, td { padding: 8px 12px; text-align: left;
         border-bottom: 1px solid var(--border); vertical-align: top; }
th { background: #f6f8fa; font-weight: 600; font-size: 12px;
     text-transform: uppercase; letter-spacing: 0.04em; color: var(--muted); }
tr:last-child td { border-bottom: none; }
.verdict { font-weight: 600; }
.verdict.equivalent { color: var(--equiv); }
.verdict.divergent_return,
.verdict.divergent_exception,
.verdict.divergent_side_effect { color: var(--divergent); }
.verdict.undecided { color: var(--undecided); }
.case-id { font-family: ui-monospace, "SF Mono", Menlo, monospace;
           font-size: 12px; color: var(--muted); }
.summary-cell { font-family: ui-monospace, "SF Mono", Menlo, monospace;
                font-size: 12px; }
""".strip()


def render_html_report(
    *,
    summary: RunSummary,
    comparisons: Iterable[OutcomeComparison],
    title: str = "equivalence-guard report",
) -> str:
    """Return a self-contained HTML document as a string."""

    rows = "".join(_render_row(comparison) for comparison in comparisons)
    tiles = _render_tiles(summary)
    body = (
        f'<h1>{html.escape(title)}</h1>'
        f'<div class="meta">{html.escape(summary.class_fqn)} '
        f'&middot; {summary.case_count} cases</div>'
        f'<div class="summary">{tiles}</div>'
        f'<table><thead><tr>'
        f'<th>Case</th><th>Verdict</th><th>Summary</th>'
        f'</tr></thead><tbody>{rows}</tbody></table>'
    )
    return (
        '<!doctype html>\n'
        '<html lang="en">\n'
        '<head>\n'
        '<meta charset="utf-8">\n'
        f'<title>{html.escape(title)}</title>\n'
        f'<style>{_STYLE}</style>\n'
        '</head>\n'
        f'<body>\n{body}\n</body>\n'
        '</html>\n'
    )


def _render_tiles(summary: RunSummary) -> str:
    counts = summary.counts_by_verdict
    pieces = [
        _tile("equiv", "Equivalent", counts.get(OutcomeVerdict.EQUIVALENT.value, 0)),
        _tile(
            "divergent",
            "Divergent",
            sum(
                count
                for verdict, count in counts.items()
                if verdict.startswith("divergent_")
            ),
        ),
        _tile(
            "undecided",
            "Undecided",
            counts.get(OutcomeVerdict.UNDECIDED.value, 0),
        ),
        _tile("", "Total", summary.case_count),
    ]
    return "".join(pieces)


def _tile(css_class: str, label: str, value: int) -> str:
    classes = f"tile {css_class}".strip()
    return (
        f'<div class="{classes}">'
        f'<div class="label">{html.escape(label)}</div>'
        f'<div class="value">{value}</div>'
        f'</div>'
    )


def _render_row(comparison: OutcomeComparison) -> str:
    verdict = comparison.verdict.value
    return (
        '<tr>'
        f'<td class="case-id">{html.escape(comparison.case_id)}</td>'
        f'<td class="verdict {verdict}">{html.escape(verdict)}</td>'
        f'<td class="summary-cell">{html.escape(comparison.summary)}</td>'
        '</tr>'
    )
