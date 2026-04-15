from equivalence_guard.diff import diff_classes
from equivalence_guard.schemas import (
    MethodParameter,
    PublicClass,
    PublicField,
    PublicMethod,
)


def _method(
    name: str,
    descriptor: str,
    *,
    is_static: bool = False,
    parameters: tuple[MethodParameter, ...] = (),
    return_descriptor: str = "V",
) -> PublicMethod:
    return PublicMethod(
        name=name,
        descriptor=descriptor,
        is_static=is_static,
        parameters=parameters,
        return_descriptor=return_descriptor,
    )


def _class(
    name: str = "x.Y",
    *,
    methods: tuple[PublicMethod, ...] = (),
    fields: tuple[PublicField, ...] = (),
) -> PublicClass:
    return PublicClass(fqn=name, methods=methods, fields=fields)


def test_identical_classes_produce_empty_diff() -> None:
    method = _method("hello", "()V")
    diff = diff_classes(
        before=_class(methods=(method,)),
        after=_class(methods=(method,)),
    )
    assert diff.is_empty


def test_removed_method_shows_in_removed() -> None:
    before = _class(methods=(_method("doomed", "()V"),))
    after = _class(methods=())
    diff = diff_classes(before=before, after=after)
    assert {method.name for method in diff.removed_methods} == {"doomed"}
    assert diff.added_methods == ()


def test_added_method_shows_in_added() -> None:
    before = _class(methods=())
    after = _class(methods=(_method("hello", "()V"),))
    diff = diff_classes(before=before, after=after)
    assert {method.name for method in diff.added_methods} == {"hello"}
    assert diff.removed_methods == ()


def test_overload_change_registers_as_remove_plus_add() -> None:
    before = _class(methods=(_method("hello", "()V"),))
    after = _class(methods=(_method("hello", "(Ljava/lang/String;)V"),))
    diff = diff_classes(before=before, after=after)
    assert len(diff.removed_methods) == 1
    assert len(diff.added_methods) == 1
    assert diff.changed_methods == ()


def test_static_modifier_change_is_a_changed_method() -> None:
    instance = _method("hello", "()V", is_static=False)
    static = _method("hello", "()V", is_static=True)
    diff = diff_classes(
        before=_class(methods=(instance,)),
        after=_class(methods=(static,)),
    )
    assert len(diff.changed_methods) == 1
    assert diff.changed_methods[0].before.is_static is False
    assert diff.changed_methods[0].after.is_static is True


def test_field_diff_buckets_correctly() -> None:
    before = _class(
        fields=(
            PublicField(name="seed", type_descriptor="J"),
            PublicField(name="name", type_descriptor="Ljava/lang/String;"),
        )
    )
    after = _class(
        fields=(
            PublicField(name="name", type_descriptor="Ljava/lang/String;"),
            PublicField(name="created_at", type_descriptor="J"),
        )
    )
    diff = diff_classes(before=before, after=after)
    assert diff.removed_field_names == ("seed",)
    assert diff.added_field_names == ("created_at",)
