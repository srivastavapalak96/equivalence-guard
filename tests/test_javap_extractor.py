from pathlib import Path

import pytest

from equivalence_guard.extraction import JavapExtractorError, parse_javap_output


FIXTURE_DIR = Path(__file__).parent / "fixtures" / "javap"


def _load(name: str) -> str:
    return (FIXTURE_DIR / name).read_text()


def test_parse_calculator_class_metadata() -> None:
    public_class = parse_javap_output(_load("Calculator.txt"))
    assert public_class.fqn == "com.example.Calculator"
    assert public_class.is_interface is False
    assert public_class.super_fqn is None


def test_parse_calculator_lists_methods() -> None:
    public_class = parse_javap_output(_load("Calculator.txt"))
    method_names = {method.name for method in public_class.methods}
    assert {"add", "greet", "mean"} <= method_names


def test_parse_calculator_extracts_static_method() -> None:
    public_class = parse_javap_output(_load("Calculator.txt"))
    mean = next(method for method in public_class.methods if method.name == "mean")
    assert mean.is_static is True
    assert mean.return_descriptor == "D"
    assert mean.parameters[0].type_descriptor == "[D"


def test_parse_calculator_lists_one_field() -> None:
    public_class = parse_javap_output(_load("Calculator.txt"))
    field_names = [field.name for field in public_class.fields]
    assert field_names == ["seed"]


def test_expected_fqn_mismatch_raises() -> None:
    with pytest.raises(JavapExtractorError):
        parse_javap_output(_load("Calculator.txt"), expected_fqn="com.example.NotIt")


def test_parse_interface_marks_is_interface() -> None:
    public_class = parse_javap_output(_load("Greeter.txt"))
    assert public_class.fqn == "com.example.Greeter"
    assert public_class.is_interface is True
    method_names = {method.name for method in public_class.methods}
    assert {"greet", "shutdown"} <= method_names
