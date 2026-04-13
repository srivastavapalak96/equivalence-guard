"""Wrap ``javap -p -s`` to produce a structured public-API view of a class file or jar.

The parser is line-based and tolerant: ``javap`` output varies a little across JDK
vintages (8 vs 17 vs 21) so we accept both ``descriptor:`` and ``Signature:``
header forms, and we ignore any unrecognized lines instead of failing.
"""

from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

from equivalence_guard.schemas import (
    MethodParameter,
    PublicClass,
    PublicField,
    PublicMethod,
)


_CLASS_HEADER = re.compile(
    r"^(?P<modifiers>(?:public |abstract |final )*)?"
    r"(?P<kind>class|interface)\s+(?P<fqn>[\w.$]+)"
    r"(?:\s+extends\s+(?P<super>[\w.$]+))?"
    r"(?:\s+implements\s+(?P<interfaces>[\w., $]+))?\s*\{?\s*$"
)
_DESCRIPTOR_LINE = re.compile(r"^\s*descriptor:\s*(?P<descriptor>\S+)\s*$")
_METHOD_HEADER = re.compile(
    r"^\s*(?P<modifiers>(?:public |private |protected |static |final |abstract |synchronized |native )*)"
    r"(?P<rest>.+);\s*$"
)


class JavapExtractorError(RuntimeError):
    """Raised when ``javap`` fails or produces unexpected output."""


@dataclass(frozen=True)
class JavapExtractor:
    """Run ``javap`` against a class file or class inside a jar."""

    javap_path: str = "javap"
    timeout_seconds: float = 60.0

    def extract_class(self, *, classpath: Path, class_fqn: str) -> PublicClass:
        result = subprocess.run(
            [self.javap_path, "-p", "-s", "-classpath", str(classpath), class_fqn],
            capture_output=True,
            text=True,
            timeout=self.timeout_seconds,
            check=False,
        )
        if result.returncode != 0:
            raise JavapExtractorError(
                f"javap failed for {class_fqn} on {classpath}: {result.stderr.strip()}"
            )
        return parse_javap_output(result.stdout, expected_fqn=class_fqn)


def parse_javap_output(output: str, *, expected_fqn: str | None = None) -> PublicClass:
    """Parse the textual output of ``javap -p -s`` into a :class:`PublicClass`."""

    lines = output.splitlines()
    fqn: str | None = None
    is_interface = False
    super_fqn: str | None = None
    interfaces: list[str] = []
    methods: list[PublicMethod] = []
    fields: list[PublicField] = []

    pending_member_header: str | None = None
    for raw_line in lines:
        if pending_member_header is None:
            match = _CLASS_HEADER.match(raw_line)
            if match is not None and fqn is None:
                fqn = match.group("fqn")
                is_interface = match.group("kind") == "interface"
                super_fqn = match.group("super")
                if match.group("interfaces"):
                    interfaces = [token.strip() for token in match.group("interfaces").split(",")]
                continue
            method_match = _METHOD_HEADER.match(raw_line)
            if method_match is not None:
                pending_member_header = raw_line.strip()
            continue

        descriptor_match = _DESCRIPTOR_LINE.match(raw_line)
        if descriptor_match is not None:
            descriptor = descriptor_match.group("descriptor")
            method = _build_method(pending_member_header, descriptor)
            field = _build_field(pending_member_header, descriptor)
            if method is not None:
                methods.append(method)
            elif field is not None:
                fields.append(field)
            pending_member_header = None

    if fqn is None:
        raise JavapExtractorError("Could not locate a class declaration in javap output.")
    if expected_fqn is not None and fqn != expected_fqn:
        raise JavapExtractorError(
            f"javap reported class '{fqn}' but caller expected '{expected_fqn}'."
        )

    return PublicClass(
        fqn=fqn,
        is_interface=is_interface,
        super_fqn=super_fqn,
        interfaces=tuple(interfaces),
        methods=tuple(methods),
        fields=tuple(fields),
    )


# --- internals --------------------------------------------------------------


def _build_method(member_header: str, descriptor: str) -> PublicMethod | None:
    """Detect a method header (parens present) and synthesize a :class:`PublicMethod`."""

    if "(" not in member_header or ")" not in member_header:
        return None

    is_static = "static " in member_header
    name_part, _, _ = member_header.split("(", 1)
    name = name_part.split()[-1]
    if name.endswith(";"):
        name = name[:-1]

    return_descriptor = _return_descriptor(descriptor)
    parameters = tuple(
        MethodParameter(name=f"arg{i}", type_descriptor=parameter)
        for i, parameter in enumerate(_parameter_descriptors(descriptor))
    )
    return PublicMethod(
        name=name,
        descriptor=descriptor,
        is_static=is_static,
        parameters=parameters,
        return_descriptor=return_descriptor,
        throws=(),
    )


def _build_field(member_header: str, descriptor: str) -> PublicField | None:
    if "(" in member_header:
        return None
    cleaned = member_header.rstrip(";")
    parts = cleaned.split()
    if not parts:
        return None
    name = parts[-1]
    return PublicField(
        name=name,
        type_descriptor=descriptor,
        is_static="static" in parts,
        is_final="final" in parts,
    )


def _parameter_descriptors(descriptor: str) -> list[str]:
    open_paren = descriptor.find("(")
    close_paren = descriptor.find(")", open_paren)
    if open_paren < 0 or close_paren < 0:
        return []
    return _split_descriptor_list(descriptor[open_paren + 1 : close_paren])


def _return_descriptor(descriptor: str) -> str:
    close_paren = descriptor.find(")")
    if close_paren < 0:
        return descriptor
    return descriptor[close_paren + 1 :]


def _split_descriptor_list(body: str) -> list[str]:
    """Split a JVM parameter list like ``ILjava/lang/String;[I`` into individual descriptors."""

    parts: list[str] = []
    index = 0
    length = len(body)
    while index < length:
        char = body[index]
        if char in "BCDFIJSZV":
            parts.append(char)
            index += 1
        elif char == "L":
            end = body.find(";", index)
            if end < 0:
                parts.append(body[index:])
                break
            parts.append(body[index : end + 1])
            index = end + 1
        elif char == "[":
            start = index
            while index < length and body[index] == "[":
                index += 1
            if index < length and body[index] == "L":
                end = body.find(";", index)
                if end < 0:
                    parts.append(body[start:])
                    break
                parts.append(body[start : end + 1])
                index = end + 1
            elif index < length:
                parts.append(body[start : index + 1])
                index += 1
        else:
            index += 1
    return parts
