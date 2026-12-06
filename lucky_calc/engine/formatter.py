"""Форматирование результатов вычислений."""

import math
import multiprocessing
import re

from .functions import State
from .parser import normalize, safe_eval

_SYMBOLIC_RE = re.compile(
    r"\b(?:diff|integrate|solve|limit|simplify|expand|factor|series)\s*\("
)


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


def _symbolic_worker(expr, degrees, conn):
  try:
    State.degrees = degrees
    conn.send(("ok", format_result(safe_eval(expr))))
  except Exception as exc:
    conn.send(("err", type(exc).__name__, str(exc)))
  finally:
    conn.close()


def _eval_with_timeout(norm_expr, timeout=5.0):
  ctx = multiprocessing.get_context("spawn")
  parent_conn, child_conn = ctx.Pipe(duplex=False)
  proc = ctx.Process(
      target=_symbolic_worker,
      args=(norm_expr, State.degrees, child_conn),
      daemon=True,
  )
  proc.start()
  child_conn.close()
  try:
    if not parent_conn.poll(timeout):
      proc.terminate()
      proc.join(0.5)
      if proc.is_alive():
        proc.kill()
        proc.join()
      raise TimeoutError("вычисление заняло слишком много времени")
    try:
      status, *payload = parent_conn.recv()
    except EOFError:
      raise ValueError("ошибка вычисления")
    proc.join(1.0)
  finally:
    parent_conn.close()
  if status == "ok":
    return payload[0]
  err_name, msg = payload
  if err_name == "ZeroDivisionError":
    raise ZeroDivisionError(msg)
  raise ValueError(msg)


def calculate(expr, timeout=5.0):
  norm = normalize(expr)
  if _SYMBOLIC_RE.search(norm):
    return _eval_with_timeout(norm, timeout=timeout)
  return format_result(safe_eval(norm))
