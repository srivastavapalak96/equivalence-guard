"""Verify the harness captures stdout/stderr writes and the comparator
flags side-effect drift even when return values match.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

from equivalence_guard.runner import (
    HARNESS_JAR_DEFAULT,
    InvocationCase,
    OutcomeVerdict,
    PairedRunner,
    compare_outcomes,
)


def _javac_available() -> bool:
    return shutil.which("javac") is not None and shutil.which("jar") is not None


def _harness_built() -> bool:
    return HARNESS_JAR_DEFAULT.exists()


def _build_jar(*, body: str, work_dir: Path, out_jar: Path) -> Path:
    pkg = work_dir / "src" / "com" / "example"
    pkg.mkdir(parents=True, exist_ok=True)
    source = pkg / "Loud.java"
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


SILENT = """
package com.example;
public class Loud {
    public Loud() {}
    public int compute(int a, int b) { return a + b; }
}
""".strip()

CHATTY = """
package com.example;
public class Loud {
    public Loud() {}
    public int compute(int a, int b) {
        System.err.println("LEGACY: about to compute");
        return a + b;
    }
}
""".strip()


def test_side_effect_difference_is_caught(tmp_path: Path) -> None:
    if not _javac_available():
        pytest.skip("javac/jar not on PATH")
    if not _harness_built():
        pytest.skip("harness jar not built")

    silent_jar = _build_jar(
        body=SILENT, work_dir=tmp_path / "silent", out_jar=tmp_path / "silent.jar"
    )
    chatty_jar = _build_jar(
        body=CHATTY, work_dir=tmp_path / "chatty", out_jar=tmp_path / "chatty.jar"
    )

    case = InvocationCase(
        case_id="compute#0",
        class_fqn="com.example.Loud",
        method_name="compute",
        descriptor="(II)I",
        arguments=(1, 2),
    )
    runner = PairedRunner()
    before, after = runner.run_case(
        case=case, jar_before=silent_jar, jar_after=chatty_jar
    )

    assert before.return_value == 3
    assert after.return_value == 3
    assert before.side_effect_log == ()
    assert any("LEGACY: about to compute" in entry for entry in after.side_effect_log)

    verdict = compare_outcomes(before=before, after=after).verdict
    assert verdict is OutcomeVerdict.DIVERGENT_SIDE_EFFECT


def test_no_side_effects_when_method_is_quiet(tmp_path: Path) -> None:
    if not _javac_available():
        pytest.skip("javac/jar not on PATH")
    if not _harness_built():
        pytest.skip("harness jar not built")

    silent_jar = _build_jar(
        body=SILENT, work_dir=tmp_path / "silent", out_jar=tmp_path / "silent.jar"
    )
    case = InvocationCase(
        case_id="compute#0",
        class_fqn="com.example.Loud",
        method_name="compute",
        descriptor="(II)I",
        arguments=(7, 8),
    )
    runner = PairedRunner()
    before, after = runner.run_case(
        case=case, jar_before=silent_jar, jar_after=silent_jar
    )
    assert before.side_effect_log == ()
    assert after.side_effect_log == ()
