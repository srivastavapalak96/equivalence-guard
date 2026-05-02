# Contributing

## Local setup

```bash
python3 -m venv .venv && source .venv/bin/activate
make install
make check        # ruff + mypy --strict + unit tests
```

If you're touching the JVM harness:

```bash
mvn -q -DskipTests -f tools/runner-harness/pom.xml package
EQ_INTEGRATION=1 python -m pytest tests/integration -q
```

## Conventions

- All shared types live in `src/equivalence_guard/schemas.py` as Pydantic models with `extra="forbid"`.
- New external systems get their own subpackage under `src/equivalence_guard/` with an `__init__.py` that exports the public API.
- Subprocess invocations go through `subprocess.run(...)` with explicit `capture_output=True, text=True, timeout=...`.
- One feature per commit. Tests for a feature go in the next commit.
- Imperative subject lines, lowercase, optionally prefixed with a scope (`pbt:`, `runner:`, `cli:`, `tests:`, `docs:`, `ci:`, `fix:`).

## Quality gates

Before opening a PR, all three of these must pass locally:

```bash
ruff check src tests
mypy --strict src
python -m pytest -q
```

If you touch anything under `src/equivalence_guard/runner/`, `tools/runner-harness/`, or `tests/integration/`, also run:

```bash
EQ_INTEGRATION=1 python -m pytest tests/integration -q
```
