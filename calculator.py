#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Совместимая точка входа для запуска из корня репозитория."""

import multiprocessing

from lucky_calc.__main__ import main
from lucky_calc.engine import (
    NAMESPACE,
    State,
    build_namespace,
    calculate,
    format_result,
    normalize,
    safe_eval,
)
from lucky_calc.paths import find_asset, resource_path
from lucky_calc.ui import CalculatorApp

__all__ = [
    "CalculatorApp",
    "NAMESPACE",
    "State",
    "build_namespace",
    "calculate",
    "find_asset",
    "format_result",
    "main",
    "normalize",
    "resource_path",
    "safe_eval",
]

if __name__ == "__main__":
  multiprocessing.freeze_support()
  main()
