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
    omitted, every public method is exercised.
    """

    selected = _select_methods(public_class.methods, method_filter)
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
    methods: tuple[PublicMethod, ...],
    method_filter: Iterable[str] | None,
) -> list[PublicMethod]:
    if method_filter is None:
        return list(methods)
    keep = set(method_filter)
    return [method for method in methods if method.name in keep]


def _method_seed(base_seed: int, method: PublicMethod) -> int:
    """Mix the base seed with the method descriptor so two methods don't share a stream."""

    return (base_seed * 1_000_003) ^ hash(method.descriptor) & 0xFFFF_FFFF
