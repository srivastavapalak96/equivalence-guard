"""Shared Pydantic types for cross-component contracts."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class _Base(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, frozen=True)


class MethodParameter(_Base):
    name: str = Field(min_length=1)
    type_descriptor: str = Field(min_length=1)


class PublicMethod(_Base):
    name: str = Field(min_length=1)
    descriptor: str = Field(min_length=1)
    is_static: bool = False
    parameters: tuple[MethodParameter, ...] = ()
    return_descriptor: str = Field(min_length=1)
    throws: tuple[str, ...] = ()


class PublicField(_Base):
    name: str = Field(min_length=1)
    type_descriptor: str = Field(min_length=1)
    is_static: bool = False
    is_final: bool = False


class PublicClass(_Base):
    fqn: str = Field(min_length=1)
    is_interface: bool = False
    super_fqn: str | None = None
    interfaces: tuple[str, ...] = ()
    methods: tuple[PublicMethod, ...] = ()
    fields: tuple[PublicField, ...] = ()


class PublicApi(_Base):
    classes: tuple[PublicClass, ...] = ()

    def class_count(self) -> int:
        return len(self.classes)
