PYTHON ?= $(shell if [ -x .venv/bin/python ]; then echo .venv/bin/python; else echo python3; fi)
HARNESS_JAR := tools/runner-harness/target/runner-harness.jar

.PHONY: install test lint typecheck check harness integration clean

install:
	$(PYTHON) -m pip install -e ".[dev]"

test:
	$(PYTHON) -m pytest -q

lint:
	$(PYTHON) -m ruff check src tests

typecheck:
	$(PYTHON) -m mypy --strict src

check: lint typecheck test

harness:
	mvn -q -DskipTests -f tools/runner-harness/pom.xml package

integration: harness
	EQ_INTEGRATION=1 $(PYTHON) -m pytest -q tests/integration

clean:
	rm -rf .pytest_cache .mypy_cache .ruff_cache build dist *.egg-info
	rm -rf tools/runner-harness/target
