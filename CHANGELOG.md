# Changelog

All user-facing changes are tracked here. Pre-1.0 the format is intentionally loose.

## Unreleased

### Added
- `eq-guard --check before.jar after.jar com.example.Foo` runs the full
  equivalence pipeline and emits a JSON report.
- `--report-html PATH` writes a self-contained, framework-free HTML report
  alongside the JSON output (no jinja2, no JS, opens in any browser).
- JVM harness captures stdout/stderr writes per invocation as an ordered
  side-effect log; the comparator flags `divergent_side_effect` when the
  two variants log differently even with matching return values.
- Reporting layer with summary + per-case verdicts and CI-friendly exit codes
  (`0` = clean, `1` = undecided when strict, `2` = divergent).
- Integration test suite (gated on `EQ_INTEGRATION=1`) that compiles two
  jar variants on the fly and exercises the full pipeline.

### Empirical study
- Round 1 (N=6 hand-curated micro-cases): 6/6 cases classified correctly
  (4 TP, 2 TN, 0 FP, 0 FN). Reproducible via
  `python benchmarks/run_benchmarks.py`. See `docs/empirical-study.md`.

### Fixed
- Synthesizer no longer produces invocation cases for the constructor entry
  surfaced by javap (which is named after the class FQN).
