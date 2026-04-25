"""End-to-end: compile two variants of the same class, invoke both via the
harness, and assert the comparator reports a divergent return value.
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


SAMPLE_DIR = (
    Path(__file__).parent
    / "sample_projects"
    / "adder"
    / "src"
    / "main"
    / "java"
    / "com"
    / "example"
)


def _javac_available() -> bool:
    return shutil.which("javac") is not None and shutil.which("jar") is not None


def _harness_jar_built() -> bool:
    return HARNESS_JAR_DEFAULT.exists()


def _build_jar(*, source: Path, output_jar: Path, work_dir: Path) -> Path:
    classes_dir = work_dir / "classes"
    classes_dir.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["javac", "-d", str(classes_dir), str(source)],
        check=True,
        capture_output=True,
    )
    subprocess.run(
        ["jar", "cf", str(output_jar), "-C", str(classes_dir), "."],
        check=True,
        capture_output=True,
    )
    return output_jar


def _write_variant(work_dir: Path, body: str) -> Path:
    pkg = work_dir / "src" / "com" / "example"
    pkg.mkdir(parents=True, exist_ok=True)
    source = pkg / "Adder.java"
    source.write_text(body)
    return source


def test_harness_invokes_both_variants_and_reports_divergence(
    tmp_path: Path,
) -> None:
    if not _javac_available():
        pytest.skip("javac/jar not on PATH")
    if not _harness_jar_built():
        pytest.skip(
            "harness jar not built; run "
            "`mvn -q -DskipTests package` in tools/runner-harness/"
        )

    before_dir = tmp_path / "before"
    after_dir = tmp_path / "after"
    before_source = _write_variant(
        before_dir,
        SAMPLE_DIR.joinpath("Adder.java").read_text(),
    )
    after_source = _write_variant(
        after_dir,
        SAMPLE_DIR.joinpath("Adder.java")
        .read_text()
        .replace("return a + b;", "return a + b + 1;"),
    )

    before_jar = _build_jar(
        source=before_source,
        output_jar=tmp_path / "before.jar",
        work_dir=before_dir,
    )
    after_jar = _build_jar(
        source=after_source,
        output_jar=tmp_path / "after.jar",
        work_dir=after_dir,
    )

    runner = PairedRunner()
    case = InvocationCase(
        case_id="add#0",
        class_fqn="com.example.Adder",
        method_name="add",
        descriptor="(II)I",
        arguments=(3, 4),
    )

    before_outcome, after_outcome = runner.run_case(
        case=case, jar_before=before_jar, jar_after=after_jar
    )

    assert before_outcome.return_value == 7
    assert after_outcome.return_value == 8
    comparison = compare_outcomes(before=before_outcome, after=after_outcome)
    assert comparison.verdict is OutcomeVerdict.DIVERGENT_RETURN


def test_identical_variants_are_equivalent(tmp_path: Path) -> None:
    if not _javac_available():
        pytest.skip("javac/jar not on PATH")
    if not _harness_jar_built():
        pytest.skip("harness jar not built")

    body = SAMPLE_DIR.joinpath("Adder.java").read_text()
    before_dir = tmp_path / "before"
    after_dir = tmp_path / "after"
    before_source = _write_variant(before_dir, body)
    after_source = _write_variant(after_dir, body)

    before_jar = _build_jar(
        source=before_source,
        output_jar=tmp_path / "before.jar",
        work_dir=before_dir,
    )
    after_jar = _build_jar(
        source=after_source,
        output_jar=tmp_path / "after.jar",
        work_dir=after_dir,
    )

    case = InvocationCase(
        case_id="add#0",
        class_fqn="com.example.Adder",
        method_name="add",
        descriptor="(II)I",
        arguments=(10, 11),
    )
    runner = PairedRunner()
    before_outcome, after_outcome = runner.run_case(
        case=case, jar_before=before_jar, jar_after=after_jar
    )
    assert compare_outcomes(before=before_outcome, after=after_outcome).is_equivalent
