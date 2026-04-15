"""Structural diff between two ``PublicClass`` snapshots."""

from __future__ import annotations

from dataclasses import dataclass

from equivalence_guard.schemas import PublicClass, PublicMethod


@dataclass(frozen=True)
class ChangedMethod:
    """A method present in both snapshots but with a different descriptor or modifier set."""

    name: str
    before: PublicMethod
    after: PublicMethod


@dataclass(frozen=True)
class ApiDiff:
    """Result of comparing two class snapshots."""

    removed_methods: tuple[PublicMethod, ...]
    added_methods: tuple[PublicMethod, ...]
    changed_methods: tuple[ChangedMethod, ...]
    removed_field_names: tuple[str, ...]
    added_field_names: tuple[str, ...]

    @property
    def is_empty(self) -> bool:
        return (
            not self.removed_methods
            and not self.added_methods
            and not self.changed_methods
            and not self.removed_field_names
            and not self.added_field_names
        )


def diff_classes(*, before: PublicClass, after: PublicClass) -> ApiDiff:
    """Return the structural delta from ``before`` to ``after``.

    Methods are keyed by ``(name, descriptor)`` so an overload change registers
    as one removal + one addition rather than as a 'changed' method.
    """

    before_methods = {(m.name, m.descriptor): m for m in before.methods}
    after_methods = {(m.name, m.descriptor): m for m in after.methods}

    removed = tuple(
        method for key, method in before_methods.items() if key not in after_methods
    )
    added = tuple(
        method for key, method in after_methods.items() if key not in before_methods
    )

    changed: list[ChangedMethod] = []
    for key, before_method in before_methods.items():
        after_method = after_methods.get(key)
        if after_method is None:
            continue
        if before_method != after_method:
            changed.append(
                ChangedMethod(name=before_method.name, before=before_method, after=after_method)
            )

    before_field_names = {field.name for field in before.fields}
    after_field_names = {field.name for field in after.fields}

    return ApiDiff(
        removed_methods=removed,
        added_methods=added,
        changed_methods=tuple(changed),
        removed_field_names=tuple(sorted(before_field_names - after_field_names)),
        added_field_names=tuple(sorted(after_field_names - before_field_names)),
    )
