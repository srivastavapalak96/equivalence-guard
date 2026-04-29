"""End-to-end: build two jars on disk, invoke the CLI's --check pipeline,
parse the JSON report and assert exit code + verdicts.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from equivalence_guard.runner import HARNESS_JAR_DEFAULT


def _javac_available() -> bool:
    return shutil.which("javac") is not None and shutil.which("jar") is not None


def _harness_built() -> bool:
    return HARNESS_JAR_DEFAULT.exists()


def _build_jar(*, body: str, work_dir: Path, out_jar: Path) -> Path:
    pkg = work_dir / "src" / "com" / "example"
    pkg.mkdir(parents=True, exist_ok=True)
    source = pkg / "Adder.java"
    source.write_text(body)
    classes = work_dir / "classes"
    classes.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["javac", "-d", str(classes), str(source)], check=True, capture_output=True
    )
    subprocess.run(
        ["jar", "cf", str(out_jar), "-C", str(classes), "."],
        check=True,
        capture_output=True,
    )
    return out_jar


CLEAN = """
package com.example;
public class Adder {
    public Adder() {}
    public int add(int a, int b) { return a + b; }
}
""".strip()

BUGGY = """
package com.example;
public class Adder {
    public Adder() {}
    public int add(int a, int b) { return a + b + 1; }
}
""".strip()


def _run_cli(*args: str) -> tuple[int, str]:
    result = subprocess.run(
        [sys.executable, "-m", "equivalence_guard", *args],
        capture_output=True,
        text=True,
        check=False,
    )
    return result.returncode, result.stdout


def test_check_cli_reports_divergent_pipeline(tmp_path: Path) -> None:
    if not _javac_available():
        pytest.skip("javac/jar not on PATH")
    if not _harness_built():
        pytest.skip("harness jar not built")

    before_jar = _build_jar(
        body=CLEAN, work_dir=tmp_path / "before", out_jar=tmp_path / "before.jar"
    )
    after_jar = _build_jar(
        body=BUGGY, work_dir=tmp_path / "after", out_jar=tmp_path / "after.jar"
    )

    exit_code, stdout = _run_cli(
        "--check",
        str(before_jar),
        str(after_jar),
        "com.example.Adder",
        "--cases-per-method",
        "3",
        "--seed",
        "42",
    )
    assert exit_code == 2
    payload = json.loads(stdout)
    assert payload["summary"]["divergent_count"] == 3
    assert payload["summary"]["is_clean"] is False
    assert all(case["verdict"] == "divergent_return" for case in payload["cases"])


def test_check_cli_reports_clean_pipeline(tmp_path: Path) -> None:
    if not _javac_available():
        pytest.skip("javac/jar not on PATH")
    if not _harness_built():
        pytest.skip("harness jar not built")

    before_jar = _build_jar(
        body=CLEAN, work_dir=tmp_path / "before", out_jar=tmp_path / "before.jar"
    )
    after_jar = _build_jar(
        body=CLEAN, work_dir=tmp_path / "after", out_jar=tmp_path / "after.jar"
    )

    exit_code, stdout = _run_cli(
        "--check",
        str(before_jar),
        str(after_jar),
        "com.example.Adder",
        "--cases-per-method",
        "5",
        "--seed",
        "1",
    )
    assert exit_code == 0
    payload = json.loads(stdout)
    assert payload["summary"]["is_clean"] is True
    assert payload["summary"]["equivalent_count"] == 5
