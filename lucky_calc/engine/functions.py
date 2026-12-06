"""Математические функции и пространство имён вычислителя."""

import cmath
from decimal import Decimal  # noqa: F401
from fractions import Fraction
import math
import random
import statistics

_sp = None
_sp_loaded = False

SYMBOLIC_NAMES = frozenset({
    "x",
    "y",
    "z",
    "t",
    "diff",
    "integrate",
    "solve",
    "limit",
    "simplify",
    "expand",
    "factor",
    "series",
    "oo",
})


_MAX_POW_BITS = 100_000

_MATH_FUNCS = (
    "sinh",
    "cosh",
    "tanh",
    "asinh",
    "acosh",
    "atanh",
    "atan2",
    "hypot",
    "ceil",
    "floor",
    "trunc",
    "fabs",
    "fmod",
    "gcd",
    "lcm",
    "comb",
    "perm",
    "isqrt",
    "cbrt",
    "log2",
    "log10",
    "log1p",
    "expm1",
    "gamma",
    "lgamma",
    "erf",
    "erfc",
    "copysign",
    "ldexp",
    "remainder",
    "degrees",
    "radians",
)


class State:
  degrees = True


def _load_sympy():
  global _sp, _sp_loaded
  if not _sp_loaded:
    _sp_loaded = True
    try:
      import sympy as sp

      _sp = sp
    except ImportError:
      _sp = None
  return _sp


def _is_sym(x):
  return _sp is not None and isinstance(x, _sp.Basic)


def ensure_symbolic(ns=None):
  sp = _load_sympy()
  if sp is None:
    return False
  x, y, z, t = sp.symbols("x y z t")
  sym_ns = {
      "x": x,
      "y": y,
      "z": z,
      "t": t,
      "diff": sp.diff,
      "integrate": sp.integrate,
      "solve": sp.solve,
      "limit": sp.limit,
      "simplify": sp.simplify,
      "expand": sp.expand,
      "factor": sp.factor,
      "series": sp.series,
      "oo": sp.oo,
  }
  NAMESPACE.update(sym_ns)
  if ns is not None and ns is not NAMESPACE:
    ns.update(sym_ns)
  return True


def safe_pow(a, b, mod=None):
  if mod is not None:
    if (
        isinstance(a, bool)
        or isinstance(b, bool)
        or isinstance(mod, bool)
        or not (isinstance(a, int) and isinstance(b, int) and isinstance(mod, int))
    ):
      raise ValueError("pow с модулем принимает только целые числа")
    return pow(a, b, mod)
  if _is_sym(a) or _is_sym(b):
    return a ** b
  if isinstance(a, (int, float)) and isinstance(b, (int, float)):
    if abs(b) > 100000 and abs(a) > 1:
      raise ValueError("слишком большая степень")
    if abs(a) > 1 and b > 0:
      base_bits = a.bit_length() if isinstance(a, int) else math.log2(abs(a))
      if b * base_bits > _MAX_POW_BITS:
        raise ValueError("слишком большая степень")
  try:
    return a ** b
  except OverflowError:
    raise ValueError("слишком большое число")


def _to_rad(x):
  return math.radians(x) if State.degrees else x


def _from_rad(x):
  return math.degrees(x) if State.degrees else x


def _trig(real_fn, sym_name):
  def f(x):
    if _is_sym(x):
      return getattr(_sp, sym_name)(x)
    res = real_fn(_to_rad(x))
    return 0.0 if abs(res) < 1e-14 else res

  return f


def _inv_trig(real_fn, sym_name):
  def f(x):
    if _is_sym(x):
      return getattr(_sp, sym_name)(x)
    return _from_rad(real_fn(x))

  return f


def _sqrt(x):
  if _is_sym(x):
    return _sp.sqrt(x)
  if isinstance(x, complex) or x < 0:
    r = cmath.sqrt(x)
    return r.real if r.imag == 0 else r
  return math.sqrt(x)


def _ln(x):
  if _is_sym(x):
    return _sp.log(x)
  if isinstance(x, complex) or x < 0:
    return cmath.log(x)
  return math.log(x)


def _log(x, base=10):
  if _is_sym(x):
    return _sp.log(x, base)
  return _ln(x) / _ln(base)


def _exp(x):
  return _sp.exp(x) if _is_sym(x) else math.exp(x)


def _fact(n):
  if isinstance(n, (bool, complex)) or n != int(n) or n < 0:
    raise ValueError("факториал определён только для целых чисел >= 0")
  if n > 5000:
    raise ValueError("слишком большой аргумент факториала")
  return math.factorial(int(n))


def build_namespace():
  ns = {}
  for name in _MATH_FUNCS:
    if hasattr(math, name):
      ns[name] = getattr(math, name)
  ns.update(
      pi=math.pi,
      e=math.e,
      tau=math.tau,
      inf=math.inf,
      nan=math.nan,
      phi=(1 + math.sqrt(5)) / 2,
      i=1j,
      j=1j,
      sin=_trig(math.sin, "sin"),
      cos=_trig(math.cos, "cos"),
      tan=_trig(math.tan, "tan"),
      asin=_inv_trig(math.asin, "asin"),
      acos=_inv_trig(math.acos, "acos"),
      atan=_inv_trig(math.atan, "atan"),
      sqrt=_sqrt,
      ln=_ln,
      log=_log,
      exp=_exp,
      fact=_fact,
      abs=abs,
      round=round,
      min=min,
      max=max,
      sum=sum,
      pow=safe_pow,
      divmod=divmod,
      Fraction=Fraction,
      Decimal=Decimal,
      csqrt=cmath.sqrt,
      cexp=cmath.exp,
      clog=cmath.log,
      phase=cmath.phase,
      polar=cmath.polar,
      rect=cmath.rect,
      mean=statistics.mean,
      median=statistics.median,
      mode=statistics.mode,
      stdev=statistics.stdev,
      pstdev=statistics.pstdev,
      variance=statistics.variance,
      pvariance=statistics.pvariance,
      rand=random.random,
      randint=random.randint,
      deg=math.degrees,
      rad=math.radians,
  )
  return ns


NAMESPACE = build_namespace()
