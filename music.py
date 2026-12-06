#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Совместимая обёртка для модуля фоновой музыки."""

from lucky_calc.audio.music import BackgroundMusic, find_track, main
from lucky_calc.paths import resource_path

__all__ = ["BackgroundMusic", "find_track", "main", "resource_path"]

if __name__ == "__main__":
  main()
