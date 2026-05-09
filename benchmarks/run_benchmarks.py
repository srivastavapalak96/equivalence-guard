"""Drive ``eq-guard --check`` over every case under ``benchmarks/cases/``.

For each case directory:

1. Compile ``before/`` and ``after/`` to a jar.
2. Invoke ``eq-guard --check before.jar after.jar <class.fqn>``.
3. Parse the JSON report and bucket the verdicts.
4. Compare against the expected ``category`` + ``expected_verdict_for_all_cases``
   in ``case.yaml`` and emit per-case TP / FP / FN classification.

Output:

* ``benchmarks/results/raw/<case_id>.json``  -- the eq-guard JSON report
* ``benchmarks/results/summary.json``        -- the aggregate
* ``benchmarks/results/summary.md``          -- a human-friendly results table

Run with ``python -m benchmarks.run_benchmarks`` from the repo root, or via
``make benchmarks`` (defined alongside).
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

import yaml


REPO_ROOT = Path(__file__).resolve().parent.parent
CASES_ROOT = REPO_ROOT / "benchmarks" / "cases"
RESULTS_ROOT = REPO_ROOT / "benchmarks" / "results"
HARNESS_JAR = REPO_ROOT / "tools" / "runner-harness" / "target" / "runner-harness.jar"


@dataclass(frozen=True)
class CaseSpec:
    case_dir: Path
    case_id: str
    description: str
    class_fqn: str
    category: str
    expected_verdict: str


@dataclass
class CaseResult:
    case_id: str
    expected_category: str
    expected_verdict: str
    observed_exit_code: int
    observed_verdict_counts: dict[str, int] = field(default_factory=dict)
    classification: str = ""  # "true_positive" / "true_negative" / "false_positive" / "false_negative"
    raw_report_path: Path | None = None


def discover_cases() -> list[CaseSpec]:
    specs: list[CaseSpec] = []
    for case_dir in sorted(p for p in CASES_ROOT.iterdir() if p.is_dir()):
        manifest = case_dir / "case.yaml"
        if not manifest.exists():
            continue
        payload = yaml.safe_load(manifest.read_text())
        specs.append(
            CaseSpec(
                case_dir=case_dir,
                case_id=str(payload["id"]),
                description=str(payload.get("description", "")),
                class_fqn=str(payload["class_fqn"]),
                category=str(payload["category"]),
                expected_verdict=str(payload["expected_verdict_for_all_cases"]),
            )
        )
    return specs


def _build_jar(*, source_dir: Path, work_dir: Path, out_jar: Path) -> Path:
    classes = work_dir / "classes"
    classes.mkdir(parents=True, exist_ok=True)
    java_files = list(source_dir.rglob("*.java"))
    if not java_files:
        raise RuntimeError(f"no .java files under {source_dir}")
    subprocess.run(
        ["javac", "-d", str(classes), *(str(p) for p in java_files)],
        check=True,
        capture_output=True,
    )
    subprocess.run(
        ["jar", "cf", str(out_jar), "-C", str(classes), "."],
        check=True,
        capture_output=True,
    )
    return out_jar


def _run_eq_guard(
    *,
    before_jar: Path,
    after_jar: Path,
    class_fqn: str,
    cases_per_method: int,
    seed: int,
) -> tuple[int, dict[str, object]]:
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "equivalence_guard",
            "--check",
            str(before_jar),
            str(after_jar),
            class_fqn,
            "--cases-per-method",
            str(cases_per_method),
            "--seed",
            str(seed),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if not result.stdout.strip():
        raise RuntimeError(
            f"eq-guard produced no stdout; stderr=\n{result.stderr.strip()}"
        )
    payload = json.loads(result.stdout)
    return result.returncode, payload


def _classify(*, expected_category: str, observed_exit_code: int) -> str:
    """Assign one of true_positive / true_negative / false_positive / false_negative."""

    expected_divergent = expected_category == "behaviour-divergent"
    observed_divergent = observed_exit_code != 0
    if expected_divergent and observed_divergent:
        return "true_positive"
    if expected_divergent and not observed_divergent:
        return "false_negative"
    if not expected_divergent and observed_divergent:
        return "false_positive"
    return "true_negative"


def run_case(
    *,
    spec: CaseSpec,
    work_root: Path,
    cases_per_method: int,
    seed: int,
) -> CaseResult:
    case_work = work_root / spec.case_id
    case_work.mkdir(parents=True, exist_ok=True)

    before_jar = _build_jar(
        source_dir=spec.case_dir / "before",
        work_dir=case_work / "before",
        out_jar=case_work / "before.jar",
    )
    after_jar = _build_jar(
        source_dir=spec.case_dir / "after",
        work_dir=case_work / "after",
        out_jar=case_work / "after.jar",
    )
    exit_code, payload = _run_eq_guard(
        before_jar=before_jar,
        after_jar=after_jar,
        class_fqn=spec.class_fqn,
        cases_per_method=cases_per_method,
        seed=seed,
    )

    raw_cases = payload.get("cases")
    case_list: list[dict[str, object]] = (
        raw_cases if isinstance(raw_cases, list) else []
    )
    verdict_counts = dict(
        Counter(str(case["verdict"]) for case in case_list)
    )

    raw_path = RESULTS_ROOT / "raw" / f"{spec.case_id}.json"
    raw_path.parent.mkdir(parents=True, exist_ok=True)
    raw_path.write_text(json.dumps(payload, indent=2, sort_keys=True))

    return CaseResult(
        case_id=spec.case_id,
        expected_category=spec.category,
        expected_verdict=spec.expected_verdict,
        observed_exit_code=exit_code,
        observed_verdict_counts=verdict_counts,
        classification=_classify(
            expected_category=spec.category,
            observed_exit_code=exit_code,
        ),
        raw_report_path=raw_path.relative_to(REPO_ROOT),
    )


def write_markdown_summary(results: list[CaseResult], *, output: Path) -> None:
    counter: Counter[str] = Counter()
    for r in results:
        counter[r.classification] += 1
    tp = counter["true_positive"]
    tn = counter["true_negative"]
    fp = counter["false_positive"]
    fn = counter["false_negative"]
    total = tp + tn + fp + fn
    accuracy = (tp + tn) / total if total else 0.0

    lines = [
        "# Benchmark results",
        "",
        f"Cases: **{total}**  ",
        f"True positives: **{tp}**  ",
        f"True negatives: **{tn}**  ",
        f"False positives: **{fp}**  ",
        f"False negatives: **{fn}**  ",
        f"Accuracy: **{accuracy:.0%}**",
        "",
        "| Case | Expected | Observed | Classification |",
        "|------|----------|----------|----------------|",
    ]
    for r in results:
        observed_summary = ", ".join(
            f"{verdict}={count}"
            for verdict, count in sorted(r.observed_verdict_counts.items())
        )
        lines.append(
            f"| `{r.case_id}` | {r.expected_category} / {r.expected_verdict} "
            f"| exit={r.observed_exit_code}; {observed_summary} "
            f"| **{r.classification}** |"
        )
    lines.append("")
    output.write_text("\n".join(lines))


def main() -> int:
    parser = argparse.ArgumentParser(prog="benchmarks.run_benchmarks")
    parser.add_argument("--cases-per-method", type=int, default=10)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument(
        "--work-dir",
        type=Path,
        default=REPO_ROOT / "benchmarks" / "results" / "build",
    )
    args = parser.parse_args()

    if shutil.which("javac") is None or shutil.which("jar") is None:
        print("error: javac/jar not on PATH", file=sys.stderr)
        return 2
    if not HARNESS_JAR.exists():
        print(
            "error: harness jar missing; run `make harness` first",
            file=sys.stderr,
        )
        return 2

    specs = discover_cases()
    if not specs:
        print("error: no cases found under benchmarks/cases/", file=sys.stderr)
        return 2

    args.work_dir.mkdir(parents=True, exist_ok=True)
    results: list[CaseResult] = []
    for spec in specs:
        print(f"running {spec.case_id} ({spec.description})", file=sys.stderr)
        results.append(
            run_case(
                spec=spec,
                work_root=args.work_dir,
                cases_per_method=args.cases_per_method,
                seed=args.seed,
            )
        )

    summary_path = RESULTS_ROOT / "summary.json"
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    summary_path.write_text(
        json.dumps(
            [
                {
                    "case_id": r.case_id,
                    "expected_category": r.expected_category,
                    "expected_verdict": r.expected_verdict,
                    "observed_exit_code": r.observed_exit_code,
                    "observed_verdict_counts": r.observed_verdict_counts,
                    "classification": r.classification,
                    "raw_report_path": str(r.raw_report_path)
                    if r.raw_report_path
                    else None,
                }
                for r in results
            ],
            indent=2,
            sort_keys=True,
        )
    )
    write_markdown_summary(results, output=RESULTS_ROOT / "summary.md")

    print((RESULTS_ROOT / "summary.md").read_text())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
