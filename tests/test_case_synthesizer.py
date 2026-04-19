from equivalence_guard.pbt import synthesize_cases
from equivalence_guard.schemas import (
    MethodParameter,
    PublicClass,
    PublicMethod,
)


def _two_method_class() -> PublicClass:
    return PublicClass(
        fqn="com.example.Calculator",
        methods=(
            PublicMethod(
                name="add",
                descriptor="(II)I",
                parameters=(
                    MethodParameter(name="arg0", type_descriptor="I"),
                    MethodParameter(name="arg1", type_descriptor="I"),
                ),
                return_descriptor="I",
            ),
            PublicMethod(
                name="greet",
                descriptor="(Ljava/lang/String;)Ljava/lang/String;",
                parameters=(
                    MethodParameter(name="arg0", type_descriptor="Ljava/lang/String;"),
                ),
                return_descriptor="Ljava/lang/String;",
            ),
        ),
    )


def test_synthesize_cases_per_method() -> None:
    cases = synthesize_cases(public_class=_two_method_class(), seed=1, case_count=4)
    method_names = {case.method_name for case in cases}
    assert method_names == {"add", "greet"}
    assert sum(1 for case in cases if case.method_name == "add") == 4
    assert sum(1 for case in cases if case.method_name == "greet") == 4


def test_case_ids_are_unique() -> None:
    cases = synthesize_cases(public_class=_two_method_class(), seed=1, case_count=5)
    ids = [case.case_id for case in cases]
    assert len(ids) == len(set(ids))


def test_synthesize_is_deterministic() -> None:
    a = synthesize_cases(public_class=_two_method_class(), seed=42, case_count=3)
    b = synthesize_cases(public_class=_two_method_class(), seed=42, case_count=3)
    assert a == b


def test_method_filter_excludes_others() -> None:
    cases = synthesize_cases(
        public_class=_two_method_class(),
        seed=1,
        case_count=3,
        method_filter=["add"],
    )
    assert {case.method_name for case in cases} == {"add"}


def test_two_methods_get_different_streams() -> None:
    """Even with the same parameter shapes, two methods with different
    descriptors should produce different argument streams."""

    class_with_two_int_methods = PublicClass(
        fqn="com.example.Twin",
        methods=(
            PublicMethod(
                name="alpha",
                descriptor="(I)I",
                parameters=(MethodParameter(name="arg0", type_descriptor="I"),),
                return_descriptor="I",
            ),
            PublicMethod(
                name="beta",
                descriptor="(I)V",
                parameters=(MethodParameter(name="arg0", type_descriptor="I"),),
                return_descriptor="V",
            ),
        ),
    )
    cases = synthesize_cases(
        public_class=class_with_two_int_methods,
        seed=99,
        case_count=5,
    )
    alpha_args = [case.arguments for case in cases if case.method_name == "alpha"]
    beta_args = [case.arguments for case in cases if case.method_name == "beta"]
    assert alpha_args != beta_args
