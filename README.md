# equivalence-guard

Prove that a refactored Java module didn't change observable behavior.

![pipeline](docs/diagrams/pipeline.png)

## What it does

Given two jars (a `before.jar` and an `after.jar` of the same module), `eq-guard`:

1. Reads `javap -p -s` to extract the public API of a target class.
2. Generates deterministic property-based invocation cases per public method, seeded for replay.
3. Runs every case against both jars in one JVM, on isolated `URLClassLoader`s, and captures `(returnValue, thrownException, sideEffectLog)`.
4. Compares the two outcomes per case and emits one of `equivalent` / `divergent_return` / `divergent_exception` / `divergent_side_effect` / `undecided`.
5. Prints a JSON report and exits `0` (clean), `1` (undecided, `--block-on-undecided`) or `2` (divergent -- block the PR).

The `URLClassLoader` pairing is what lets us load the same FQN class from two different jars in one JVM without conflict; the side-effect recorder captures `stdout`/`stderr` writes per invocation, so log drift between two refactor variants is caught even when return values match.

## Quickstart

```bash
python3 -m venv .venv && source .venv/bin/activate
make install
make check                                  # ruff + mypy --strict + unit tests

# build the JVM harness once (Maven 3.9+, JDK 17+)
mvn -q -DskipTests -f tools/runner-harness/pom.xml package

# inspect the public API of a class
eq-guard --extract path/to/classes com.example.Calculator

# run the full equivalence pipeline
eq-guard --check before.jar after.jar com.example.Calculator \
         --cases-per-method 20 --seed 1 \
         --report-html report.html
```

Sample output (truncated):

```json
{
  "exit_code": 2,
  "summary": {
    "class_fqn": "com.example.Adder",
    "case_count": 3,
    "equivalent_count": 0,
    "divergent_count": 3,
    "is_clean": false
  },
  "cases": [
    {"case_id": "add#0", "verdict": "divergent_return",
     "summary": "return value: before=7756, after=7757"},
    ...
  ]
}
```

## Layout

```
src/equivalence_guard/
├── cli/                 # argparse entry point
├── extraction/          # javap -> PublicClass parser
├── pbt/                 # descriptor-driven input generation + per-class case synth
├── runner/              # invocation case shape, paired-JVM driver, outcome comparator
├── reporting/           # summary + JSON report shapes
├── diff/                # structural diff over two PublicClass snapshots
├── schemas.py           # shared Pydantic types
└── version.py
tools/runner-harness/    # JVM harness: URLClassLoader pair + side-effect recorder
tests/
├── unit (~9 files, ~43 cases)
└── integration/         # gated on EQ_INTEGRATION=1; real javac + jar + harness
```

## Running tests

```bash
make test                                          # unit only, fast
EQ_INTEGRATION=1 python -m pytest tests/integration -q   # real systems
```

CI on every push runs the unit suite; a nightly job runs the integration suite (real `javac`, real `jar`, real harness invocation).

## Empirical study

A small benchmark suite under `benchmarks/cases/` exercises the comparator
end-to-end against six hand-curated micro-cases (one per verdict shape).
Round 1 results: **6/6 cases classified correctly** (4 true positives,
2 true negatives, 0 FP, 0 FN). Methodology, threats to validity, and the
round-2 plan are written up in [`docs/empirical-study.md`](docs/empirical-study.md);
raw per-case reports are at `benchmarks/results/`.

Re-run with:

```bash
make harness
pip install -e ".[dev,benchmarks]"
python benchmarks/run_benchmarks.py --cases-per-method 5 --seed 42
```

## License

MIT.
