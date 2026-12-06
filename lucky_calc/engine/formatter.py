"""Форматирование результатов вычислений."""

import math

from .parser import normalize, safe_eval


def _format_large_int(v):
  sign = "-" if v < 0 else ""
  n = abs(v)
  bl = n.bit_length()
  if bl <= 135:
    s = str(n)
    if len(s) <= 40:
      return sign + s
  shift = max(0, bl - 100)
  scaled = n >> shift
  log10_val = math.log10(scaled) + shift * math.log10(2)
  exp = math.floor(log10_val)
  mantissa = 10 ** (log10_val - exp)
  if mantissa >= 10.0:
    mantissa /= 10.0
    exp += 1
  mant_str = f"{mantissa:.15g}"
  if mant_str == "10":
    mant_str = "1"
    exp += 1
  return f"{sign}{mant_str}e+{exp}"


def format_result(v):
  if isinstance(v, bool):
    return str(v)
  if isinstance(v, int):
    return _format_large_int(v)
  if isinstance(v, float):
    if math.isnan(v) or math.isinf(v):
      return str(v)
    if v == 0:
      return "0"
    if v == int(v) and abs(v) < 1e15:
      return str(int(v))
    return f"{v:.12g}"
  if isinstance(v, complex):
    tol = 1e-14 * abs(v)
    re = 0.0 if abs(v.real) < tol else v.real
    im = 0.0 if abs(v.imag) < tol else v.imag
    if im == 0:
      return format_result(float(re))
    sign = "+" if im >= 0 else "−"
    return f"{format_result(float(re))} {sign} {format_result(abs(float(im)))}i"
  if isinstance(v, (list, tuple)):
    return "[" + ", ".join(format_result(i) for i in v) + "]"
  return str(v)


def calculate(expr):
  return format_result(safe_eval(normalize(expr)))
