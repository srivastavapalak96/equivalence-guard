"""CLI entrypoint."""

from __future__ import annotations

import argparse
from pathlib import Path

from equivalence_guard.extraction import JavapExtractor, JavapExtractorError
from equivalence_guard.version import __version__


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="eq-guard")
    parser.add_argument("--version", action="store_true", help="print version and exit")
    parser.add_argument(
        "--extract",
        nargs=2,
        metavar=("CLASSPATH", "CLASS_FQN"),
        help="run javap and print a JSON snapshot of the public API for one class",
    )
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    if args.version:
        print(__version__)
        return 0
    if args.extract is not None:
        classpath_arg, class_fqn = args.extract
        extractor = JavapExtractor()
        try:
            public_class = extractor.extract_class(
                classpath=Path(classpath_arg),
                class_fqn=class_fqn,
            )
        except JavapExtractorError as exc:
            print(f"error: {exc}")
            return 2
        print(public_class.model_dump_json(indent=2))
        return 0
    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
