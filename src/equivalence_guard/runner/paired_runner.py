"""Drive the Java harness from Python: invoke a method against both jars,
parse the JSON outcomes, and return them as :class:`InvocationOutcome` pairs.

The Java harness is a single fat-jar produced under
``tools/runner-harness/target/runner-harness.jar``. Build it with
``mvn -q -DskipTests package`` from that directory.
"""

from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass
from pathlib import Path

from .test_case import InvocationCase, InvocationOutcome


HARNESS_JAR_DEFAULT = (
    Path(__file__).resolve().parents[3]
    / "tools"
    / "runner-harness"
    / "target"
    / "runner-harness.jar"
)


class HarnessNotBuiltError(RuntimeError):
    """Raised when the harness fat-jar is missing on disk."""


class HarnessFailureError(RuntimeError):
    """Raised when the harness itself errored (not the user's code throwing)."""


@dataclass(frozen=True)
class PairedRunner:
    """Run one :class:`InvocationCase` against a (before-jar, after-jar) pair."""

    java_executable: str = "java"
    harness_jar: Path = HARNESS_JAR_DEFAULT
    timeout_seconds: float = 60.0

    def run_case(
        self,
        *,
        case: InvocationCase,
        jar_before: Path,
        jar_after: Path,
    ) -> tuple[InvocationOutcome, InvocationOutcome]:
        """Invoke the case against both jars; return (before, after) outcomes."""

        if not self.harness_jar.exists():
            raise HarnessNotBuiltError(
                f"harness jar missing at {self.harness_jar}; "
                "run `mvn -q -DskipTests package` in tools/runner-harness/"
            )

        before = self._invoke_one(case, jar_before)
        after = self._invoke_one(case, jar_after)
        return before, after

    def _invoke_one(self, case: InvocationCase, jar: Path) -> InvocationOutcome:
        cmd = [
            self.java_executable,
            "-jar",
            str(self.harness_jar),
            str(jar),
            case.class_fqn,
            case.method_name,
            *(str(argument) for argument in case.arguments),
        ]
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=self.timeout_seconds,
            check=False,
        )
        if result.returncode != 0:
            raise HarnessFailureError(
                f"harness exited {result.returncode}: {result.stderr.strip()}"
            )
        return _parse_harness_output(result.stdout, case_id=case.case_id)


def _parse_harness_output(stdout: str, *, case_id: str) -> InvocationOutcome:
    line = stdout.strip().splitlines()[-1]
    payload = json.loads(line)
    status = payload.get("status")
    side_effects = _coerce_string_tuple(payload.get("side_effects"))
    if status == "ok":
        return InvocationOutcome(
            case_id=case_id,
            return_value=payload.get("return_value"),
            threw_exception_fqn=None,
            threw_exception_message=None,
            side_effect_log=side_effects,
        )
    if status == "threw":
        return InvocationOutcome(
            case_id=case_id,
            return_value=None,
            threw_exception_fqn=payload.get("exception_fqn"),
            threw_exception_message=payload.get("exception_message"),
            side_effect_log=side_effects,
        )
    raise HarnessFailureError(f"unexpected harness status {status!r} for case {case_id}")


def _coerce_string_tuple(value: object) -> tuple[str, ...]:
    if not isinstance(value, list):
        return ()
    return tuple(item for item in value if isinstance(item, str))
