"""Pure-data shapes for a single method invocation and its outcome."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class _Base(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, frozen=True)


class InvocationCase(_Base):
    """One concrete invocation of a public method."""

    case_id: str = Field(min_length=1)
    class_fqn: str = Field(min_length=1)
    method_name: str = Field(min_length=1)
    descriptor: str = Field(min_length=1)
    arguments: tuple[Any, ...] = ()


class InvocationOutcome(_Base):
    """Result of running an :class:`InvocationCase` against one jar."""

    case_id: str = Field(min_length=1)
    return_value: Any = None
    threw_exception_fqn: str | None = None
    threw_exception_message: str | None = None
    side_effect_log: tuple[str, ...] = ()

    @property
    def threw(self) -> bool:
        return self.threw_exception_fqn is not None
