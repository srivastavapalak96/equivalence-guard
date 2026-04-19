import pytest

from equivalence_guard.pbt import GeneratorError, generate_arguments


def test_same_seed_produces_byte_identical_runs() -> None:
    a = generate_arguments(parameter_descriptors=("I", "I"), seed=7, case_count=10)
    b = generate_arguments(parameter_descriptors=("I", "I"), seed=7, case_count=10)
    assert a == b


def test_different_seeds_produce_different_runs() -> None:
    a = generate_arguments(parameter_descriptors=("I",), seed=7, case_count=20)
    b = generate_arguments(parameter_descriptors=("I",), seed=8, case_count=20)
    assert a != b


def test_int_descriptor_yields_int_args() -> None:
    cases = generate_arguments(parameter_descriptors=("I",), seed=1, case_count=5)
    assert all(isinstance(case[0], int) for case in cases)


def test_string_descriptor_yields_str_args() -> None:
    cases = generate_arguments(
        parameter_descriptors=("Ljava/lang/String;",),
        seed=1,
        case_count=5,
    )
    assert all(isinstance(case[0], str) for case in cases)


def test_int_array_descriptor_yields_list_of_int() -> None:
    cases = generate_arguments(parameter_descriptors=("[I",), seed=1, case_count=3)
    for case in cases:
        assert isinstance(case[0], list)
        assert all(isinstance(value, int) for value in case[0])


def test_unknown_object_descriptor_returns_none() -> None:
    cases = generate_arguments(
        parameter_descriptors=("Lcom/example/MyType;",),
        seed=1,
        case_count=3,
    )
    assert all(case[0] is None for case in cases)


def test_zero_case_count_raises() -> None:
    with pytest.raises(GeneratorError):
        generate_arguments(parameter_descriptors=("I",), seed=1, case_count=0)


def test_unsupported_descriptor_raises() -> None:
    with pytest.raises(GeneratorError):
        generate_arguments(parameter_descriptors=("XYZ",), seed=1, case_count=3)


def test_multi_argument_descriptors_match_count() -> None:
    cases = generate_arguments(
        parameter_descriptors=("I", "Ljava/lang/String;", "Z"),
        seed=42,
        case_count=4,
    )
    assert len(cases) == 4
    for case in cases:
        assert len(case) == 3
        assert isinstance(case[0], int)
        assert isinstance(case[1], str)
        assert isinstance(case[2], bool)
