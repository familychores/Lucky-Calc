"""Математический движок Lucky Calc."""

from .formatter import calculate, format_result
from .functions import NAMESPACE, State, build_namespace
from .parser import normalize, safe_eval

__all__ = [
    "NAMESPACE",
    "State",
    "build_namespace",
    "calculate",
    "format_result",
    "normalize",
    "safe_eval",
]
