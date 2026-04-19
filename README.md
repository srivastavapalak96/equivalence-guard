# equivalence-guard

Prove that an AI-refactored Java module didn't change observable behavior.

## What it does (so far)

- Reads `javap -p -s` output and produces a typed `PublicApi` snapshot.
- Diffs two `PublicClass` snapshots into added / removed / changed methods + fields.
- Generates deterministic property-based test cases per public method, seeded so re-runs are byte-identical.
- Compares two `InvocationOutcome`s and classifies the result as
  `EQUIVALENT` / `DIVERGENT_RETURN` / `DIVERGENT_EXCEPTION` / `DIVERGENT_SIDE_EFFECT` / `UNDECIDED`.

## Status

Early development. Local CLI only.

## Quickstart

```bash
python3 -m venv .venv && source .venv/bin/activate
make install
make check       # ruff + mypy --strict + pytest
```

Inspect a class file:

```bash
eq-guard --extract path/to/classes com.example.Calculator
```

## Layout

```
src/equivalence_guard/
├── cli/             # argparse entry point
├── extraction/      # javap -> PublicClass parser
├── pbt/             # property-based input generation + per-class case synth
├── runner/          # invocation case shape + outcome comparator
├── diff/            # structural diff over two PublicClass snapshots
├── schemas.py       # shared Pydantic types
└── version.py
```

## License

MIT.
