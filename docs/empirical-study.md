# Empirical study: catching observable-behaviour drift in LLM-refactored Java

> Status: methodology drafted; results pending. Last updated 2026-05-08.

## Question

When an LLM agent (Claude Code, Cursor, Copilot Workspace, Aider) opens a PR
that refactors a Java module, how often does the refactor preserve observable
behaviour, and how often is `equivalence-guard` able to detect a real
divergence before merge?

## Corpus

We pick 20 small enterprise-Java migrations covering three migration shapes:

1. **Library swap**: `java.util.Date` -> `java.time` types, `commons-lang2` ->
   `commons-lang3`, `joda-time` -> `java.time`.
2. **Test framework**: JUnit 4 -> JUnit 5.
3. **Trivial cleanup**: agent-driven "tidy" passes (remove dead code, inline
   variables, convert anonymous classes to lambdas).

For each migration we have a `before.jar` (the original) and an `after.jar`
(the agent's output). Where the original ScarfBench-style corpus is not
available, we substitute hand-curated cases from public OSS repos with known
"refactor went wrong" history.

## Metrics

Per migration:

| Metric | Definition |
|---|---|
| Coverage | fraction of public methods on the changed class that reach a definitive verdict (`equivalent` or `divergent_*`, not `undecided`) |
| True positives | when the migration is known to be behaviour-divergent, did we flag at least one `divergent_*` case? |
| False positives | when the migration is known to be behaviour-preserving, did we incorrectly flag a divergence? |
| Time to result | wall-clock from `eq-guard --check ...` to JSON written |

## Threats to validity

- **Under-reach in property generation.** Random `(int, int)` inputs may never
  exercise a divergent branch (e.g. the off-by-one only fires on
  `Integer.MAX_VALUE`). Mitigation: report per-method JaCoCo coverage of the
  exercised paths so reviewers can see when the generator missed.
- **Side-effect channel is incomplete.** Stage 1 captures stdout / stderr.
  File IO and socket activity require a Byte Buddy agent (planned). When the
  agent is off, divergent file writes are silently `equivalent`.
- **Single-language scope.** JVM only; ports to .NET / Python are out of
  scope for this study but the pipeline shape is portable.
- **Constructor coverage.** The synthesizer skips constructor entries because
  the harness already default-constructs an instance per case; constructors
  that allocate large objects or open resources are therefore not exercised.

## Procedure

1. Build the harness: `mvn -q -DskipTests -f tools/runner-harness/pom.xml package`.
2. For each migration in `tests/empirical/cases/<id>/`:
   - Compile `before/` and `after/` to jars via the standard `javac + jar`
     pair.
   - Run `eq-guard --check before.jar after.jar <class.fqn>
     --cases-per-method 30 --seed 1 --report-html out/<id>.html`.
   - Capture exit code + JSON report into `out/<id>.json`.
3. Aggregate `out/*.json` into a single results table via
   `tests/empirical/aggregate.py` (planned).
4. Manually classify each migration as
   `behaviour-preserving` / `behaviour-divergent` (ground truth).
5. Compute the metrics above.

## Results

Pending. Targeted for the 2026-05-15 weekend.
