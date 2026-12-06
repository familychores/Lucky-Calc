"""Форматирование результатов вычислений."""

import math

from .parser import normalize, safe_eval


def format_result(v):
  if isinstance(v, bool):
    return str(v)
  if isinstance(v, int):
    s = str(v)
    return s if len(s) <= 40 else f"{v:.15e}"
  if isinstance(v, float):
    if math.isnan(v) or math.isinf(v):
      return str(v)
    if abs(v) < 1e-12:
      return "0"
    if v == int(v) and abs(v) < 1e15:
      return str(int(v))
    return f"{v:.12g}"
  if isinstance(v, complex):
    re = 0 if abs(v.real) < 1e-12 else v.real
    im = 0 if abs(v.imag) < 1e-12 else v.imag
    if im == 0:
      return format_result(float(re))
    sign = "+" if im >= 0 else "−"
    return f"{format_result(float(re))} {sign} {format_result(abs(float(im)))}i"
  if isinstance(v, (list, tuple)):
    return "[" + ", ".join(format_result(i) for i in v) + "]"
  return str(v)


def calculate(expr):
  return format_result(safe_eval(normalize(expr)))
