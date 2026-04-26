"""Aggregate per-case verdicts into a run-level summary."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass

from equivalence_guard.runner import OutcomeComparison, OutcomeVerdict


@dataclass(frozen=True)
class RunSummary:
    """Per-class roll-up of a run's :class:`OutcomeComparison` results."""

    class_fqn: str
    case_count: int
    counts_by_verdict: dict[str, int]

    @property
    def equivalent_count(self) -> int:
        return self.counts_by_verdict.get(OutcomeVerdict.EQUIVALENT.value, 0)

    @property
    def divergent_count(self) -> int:
        return sum(
            count
            for verdict, count in self.counts_by_verdict.items()
            if verdict.startswith("divergent_")
        )

    @property
    def is_clean(self) -> bool:
        return self.divergent_count == 0


def summarize(
    *, class_fqn: str, comparisons: list[OutcomeComparison]
) -> RunSummary:
    """Bucket every comparison by verdict and return a :class:`RunSummary`."""

    if not comparisons:
        return RunSummary(class_fqn=class_fqn, case_count=0, counts_by_verdict={})
    counter: Counter[str] = Counter()
    for comparison in comparisons:
        counter[comparison.verdict.value] += 1
    return RunSummary(
        class_fqn=class_fqn,
        case_count=len(comparisons),
        counts_by_verdict=dict(counter),
    )
