"""Gate the whole integration package on ``EQ_INTEGRATION=1``.

These tests shell out to ``javac``, ``jar``, and the harness ``java -jar``
invocation. They assume a working JDK on PATH and a built harness fat-jar.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

INTEGRATION_ENV_VAR = "EQ_INTEGRATION"
_INTEGRATION_PACKAGE_DIR = Path(__file__).parent.resolve()


def pytest_collection_modifyitems(
    config: pytest.Config, items: list[pytest.Item]
) -> None:
    if os.getenv(INTEGRATION_ENV_VAR) == "1":
        return
    skip_marker = pytest.mark.skip(
        reason=f"integration tests gated; set {INTEGRATION_ENV_VAR}=1 to run"
    )
    for item in items:
        path = Path(getattr(item, "path", item.fspath)).resolve()
        try:
            path.relative_to(_INTEGRATION_PACKAGE_DIR)
        except ValueError:
            continue
        item.add_marker(skip_marker)
