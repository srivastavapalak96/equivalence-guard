# Empirical study: catching observable-behaviour drift in LLM-refactored Java

> Status: round 1 (N=6 hand-curated micro-cases) complete. Last updated 2026-05-09.

## Question

When an LLM coding agent opens a PR that refactors a Java module, how often
does the refactor preserve observable behaviour, and how often is
`equivalence-guard` able to detect a real divergence before merge?

## Round 1 corpus (this writeup)

Six hand-curated micro-cases under `benchmarks/cases/`, covering the four
verdict categories the comparator supports:

| Case | Category | Expected verdict |
|------|----------|------------------|
| `01-trivial-rename` | behaviour-preserving | `equivalent` |
| `02-off-by-one` | behaviour-divergent | `divergent_return` |
| `03-silent-log-drop` | behaviour-divergent | `divergent_side_effect` |
| `04-exception-swap` | behaviour-divergent | `divergent_exception` |
| `05-noop-cleanup` | behaviour-preserving | `equivalent` |
| `06-state-mutation-bug` | behaviour-divergent | `divergent_return` |

Each case ships a `before/` Java source tree and an `after/` Java source tree
plus a `case.yaml` declaring the expected category and verdict. The runner
(`benchmarks/run_benchmarks.py`) compiles each pair to a jar, invokes
`eq-guard --check`, and writes per-case JSON reports + an aggregate summary.

Round 2 (planned) extends the corpus to 20 real OSS Java migrations.

## Metrics

| Metric | Definition |
|---|---|
| True positive | expected `behaviour-divergent`, observed exit code 2 |
| True negative | expected `behaviour-preserving`, observed exit code 0 |
| False positive | expected `behaviour-preserving`, observed exit code 2 |
| False negative | expected `behaviour-divergent`, observed exit code 0 |

## Round 1 results

Run with `--cases-per-method 5 --seed 42` against all 6 cases.

| Outcome | Count |
|---|---|
| True positives | 4 |
| True negatives | 2 |
| False positives | 0 |
| False negatives | 0 |
| **Accuracy** | **100%** |

Per-case verdict distribution:

| Case | Exit | Observed verdicts | Classification |
|------|------|-------------------|----------------|
| `01-trivial-rename` | 0 | `equivalent=10` | true_negative |
| `02-off-by-one` | 2 | `divergent_return=5` | true_positive |
| `03-silent-log-drop` | 2 | `divergent_side_effect=5` | true_positive |
| `04-exception-swap` | 2 | `divergent_exception=3, equivalent=2` | true_positive |
| `05-noop-cleanup` | 0 | `equivalent=5` | true_negative |
| `06-state-mutation-bug` | 2 | `divergent_return=5` | true_positive |

The full per-case JSON reports are committed under
`benchmarks/results/raw/<case_id>.json`; the aggregate machine-readable view
is at `benchmarks/results/summary.json`.

## What the round-1 numbers say (and don't)

**They say:** the four-channel comparator (return / exception / side-effect
/ undecided) does cleanly separate the three divergence classes the project
claims to handle, and the property-based generator's seeded determinism
makes the runs reproducible (re-running with the same seed produces the same
verdict counts byte-for-byte).

**They don't say:** anything about real refactors at scale. Six cases is too
few to estimate population-level rates. The cases are also constructed -- I
wrote them knowing what the comparator can detect, so the bar for true
positives is lower than it would be on real-world OSS data.

## Threats to validity (round 1)

1. **Coverage is partial.** `04-exception-swap` reports `divergent_exception=3,
   equivalent=2`: 2 of the 5 random invocations didn't pass a positive integer
   and so didn't exercise the validation branch on the after-jar. The exit
   code is still correct (2 = block) because *any* divergent case wins, but
   on a real repo this would matter for per-method coverage scoring. Round 2
   will track exercised-branch coverage via JaCoCo.
2. **Side-effect channel is stdout/stderr only.** Cases that drop a file
   write or a socket call would slip through the round-1 harness. Byte Buddy
   file-IO interception is planned; until then, the side-effect axis is
   strictly a log-channel detector.
3. **N=6, hand-curated.** Round 2 must use real OSS migrations with
   independently-known ground truth (commons-lang 2 -> 3 mapping table,
   joda-time -> java.time replacement table, JUnit 4 -> 5 conversions).
4. **Constructor coverage gap.** The harness default-constructs an instance
   per case, so refactors that change a constructor's side effects are
   currently invisible. Documented in
   [`docs/adr/0001-paired-classloader-execution.md`](adr/0001-paired-classloader-execution.md).

## Reproducing the round-1 run

```bash
make harness                                  # build the JVM harness
pip install -e ".[dev,benchmarks]"            # PyYAML for the runner
python benchmarks/run_benchmarks.py \
    --cases-per-method 5 --seed 42
```

Output lands under `benchmarks/results/`:

- `summary.md` -- the human-friendly results table
- `summary.json` -- the same results as machine-readable JSON
- `raw/<case_id>.json` -- the full `eq-guard` JSON report for each case

## Round 2 plan

1. Pick 20 real OSS migrations (5 from each of: library swap, test framework,
   trivial cleanup, observability/logging change).
2. Capture `before.jar` + `after.jar` from real release artifacts where
   available; otherwise compile from tagged commits.
3. Document each ground truth in `benchmarks/cases/<id>/case.yaml`.
4. Re-run with `--cases-per-method 30` for tighter coverage.
5. Add a JaCoCo-driven coverage column to the summary.
