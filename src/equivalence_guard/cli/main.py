"""CLI entrypoint."""

from __future__ import annotations

import argparse
from pathlib import Path

from equivalence_guard.extraction import JavapExtractor, JavapExtractorError
from equivalence_guard.pbt import synthesize_cases
from equivalence_guard.reporting import render_html_report, render_json_report, summarize
from equivalence_guard.reporting.json_report import report_to_json_string
from equivalence_guard.runner import (
    HarnessFailureError,
    HarnessNotBuiltError,
    PairedRunner,
    compare_outcomes,
)
from equivalence_guard.version import __version__


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="eq-guard")
    parser.add_argument("--version", action="store_true", help="print version and exit")
    parser.add_argument(
        "--extract",
        nargs=2,
        metavar=("CLASSPATH", "CLASS_FQN"),
        help="run javap and print a JSON snapshot of the public API for one class",
    )
    parser.add_argument(
        "--check",
        nargs=3,
        metavar=("BEFORE_JAR", "AFTER_JAR", "CLASS_FQN"),
        help="run the equivalence pipeline against the named class on both jars",
    )
    parser.add_argument(
        "--seed", type=int, default=1, help="seed for property-based input generation"
    )
    parser.add_argument(
        "--cases-per-method",
        type=int,
        default=10,
        help="number of generated invocation cases per public method",
    )
    parser.add_argument(
        "--block-on-undecided",
        action="store_true",
        help="exit non-zero when any comparison is UNDECIDED",
    )
    parser.add_argument(
        "--report-html",
        metavar="PATH",
        help="also write a self-contained HTML report to PATH",
    )
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    if args.version:
        print(__version__)
        return 0
    if args.extract is not None:
        classpath_arg, class_fqn = args.extract
        extractor = JavapExtractor()
        try:
            public_class = extractor.extract_class(
                classpath=Path(classpath_arg),
                class_fqn=class_fqn,
            )
        except JavapExtractorError as exc:
            print(f"error: {exc}")
            return 2
        print(public_class.model_dump_json(indent=2))
        return 0
    if args.check is not None:
        return _run_check(
            before_jar=Path(args.check[0]),
            after_jar=Path(args.check[1]),
            class_fqn=args.check[2],
            seed=args.seed,
            cases_per_method=args.cases_per_method,
            block_on_undecided=args.block_on_undecided,
            html_report_path=Path(args.report_html) if args.report_html else None,
        )
    parser.print_help()
    return 0


def _run_check(
    *,
    before_jar: Path,
    after_jar: Path,
    class_fqn: str,
    seed: int,
    cases_per_method: int,
    block_on_undecided: bool,
    html_report_path: Path | None,
) -> int:
    extractor = JavapExtractor()
    try:
        public_class = extractor.extract_class(classpath=before_jar, class_fqn=class_fqn)
    except JavapExtractorError as exc:
        print(f"error: {exc}")
        return 2

    cases = synthesize_cases(
        public_class=public_class, seed=seed, case_count=cases_per_method
    )
    runner = PairedRunner()
    comparisons = []
    for case in cases:
        try:
            before, after = runner.run_case(
                case=case, jar_before=before_jar, jar_after=after_jar
            )
        except (HarnessNotBuiltError, HarnessFailureError) as exc:
            print(f"error: {exc}")
            return 2
        comparisons.append(compare_outcomes(before=before, after=after))

    summary = summarize(class_fqn=class_fqn, comparisons=comparisons)
    report = render_json_report(
        summary=summary,
        comparisons=comparisons,
        block_on_undecided=block_on_undecided,
    )
    if html_report_path is not None:
        html_report_path.parent.mkdir(parents=True, exist_ok=True)
        html_report_path.write_text(
            render_html_report(summary=summary, comparisons=comparisons)
        )
    print(report_to_json_string(report))
    return report.exit_code


if __name__ == "__main__":
    raise SystemExit(main())
