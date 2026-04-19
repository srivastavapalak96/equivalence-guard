"""Property-based test-input generation driven by JVM type descriptors."""

from .case_synthesizer import synthesize_cases
from .type_generator import (
    GeneratorError,
    Strategy,
    generate_arguments,
    strategy_for_descriptor,
)

__all__ = [
    "GeneratorError",
    "Strategy",
    "generate_arguments",
    "strategy_for_descriptor",
    "synthesize_cases",
]
