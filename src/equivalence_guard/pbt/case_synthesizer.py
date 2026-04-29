"""Convert a :class:`PublicClass` snapshot into a deterministic test plan.

Each public method becomes a list of :class:`InvocationCase` instances generated
from its descriptor. The plan is content-addressable: same ``(class, seed,
case_count)`` triple produces the same plan, suitable for replay.
"""

from __future__ import annotations

from collections.abc import Iterable

from equivalence_guard.pbt.type_generator import generate_arguments
from equivalence_guard.runner.test_case import InvocationCase
from equivalence_guard.schemas import PublicClass, PublicMethod


def synthesize_cases(
    *,
    public_class: PublicClass,
    seed: int,
    case_count: int,
    method_filter: Iterable[str] | None = None,
) -> tuple[InvocationCase, ...]:
    """Build invocation cases for every (filtered) method on ``public_class``.

    ``method_filter`` is an optional set of method names to include; when
    omitted, every public method is exercised. Constructors (which javap
    surfaces as a method named after the class) are always skipped: the
    harness already default-constructs an instance before invoking the target,
    and constructors produce no observable behavior in our model.
    """

    selected = _select_methods(
        methods=public_class.methods,
        class_fqn=public_class.fqn,
        method_filter=method_filter,
    )
    cases: list[InvocationCase] = []
    for method in selected:
        descriptors = tuple(parameter.type_descriptor for parameter in method.parameters)
        argument_tuples = generate_arguments(
            parameter_descriptors=descriptors,
            seed=_method_seed(seed, method),
            case_count=case_count,
        )
        for case_index, argument_tuple in enumerate(argument_tuples):
            cases.append(
                InvocationCase(
                    case_id=f"{method.name}#{case_index}",
                    class_fqn=public_class.fqn,
                    method_name=method.name,
                    descriptor=method.descriptor,
                    arguments=argument_tuple,
                )
            )
    return tuple(cases)


def _select_methods(
    *,
    methods: tuple[PublicMethod, ...],
    class_fqn: str,
    method_filter: Iterable[str] | None,
) -> list[PublicMethod]:
    simple_name = class_fqn.rsplit(".", 1)[-1]
    callable_methods = [
        m for m in methods if m.name not in {class_fqn, simple_name, "<init>"}
    ]
    if method_filter is None:
        return callable_methods
    keep = set(method_filter)
    return [method for method in callable_methods if method.name in keep]


def _method_seed(base_seed: int, method: PublicMethod) -> int:
    """Mix the base seed with the method descriptor so two methods don't share a stream."""

    return (base_seed * 1_000_003) ^ hash(method.descriptor) & 0xFFFF_FFFF
