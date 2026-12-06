"""Математические функции и пространство имён вычислителя."""

import cmath
from decimal import Decimal  # noqa: F401
from fractions import Fraction
import math
import random
import statistics

try:
  import sympy as sp
except ImportError:
  sp = None


class State:
  degrees = True


def _is_sym(x):
  return sp is not None and isinstance(x, sp.Basic)


def _to_rad(x):
  return math.radians(x) if State.degrees else x


def _from_rad(x):
  return math.degrees(x) if State.degrees else x


def _trig(real_fn, sym_fn):
  def f(x):
    if _is_sym(x):
      return sym_fn(x)
    return real_fn(_to_rad(x))

  return f


def _inv_trig(real_fn, sym_fn):
  def f(x):
    if _is_sym(x):
      return sym_fn(x)
    return _from_rad(real_fn(x))

  return f


def _sqrt(x):
  if _is_sym(x):
    return sp.sqrt(x)
  if isinstance(x, complex) or x < 0:
    r = cmath.sqrt(x)
    return r.real if r.imag == 0 else r
  return math.sqrt(x)


def _ln(x):
  if _is_sym(x):
    return sp.log(x)
  if isinstance(x, complex) or x < 0:
    return cmath.log(x)
  return math.log(x)


def _log(x, base=10):
  if _is_sym(x):
    return sp.log(x, base)
  return _ln(x) / _ln(base)


def _exp(x):
  return sp.exp(x) if _is_sym(x) else math.exp(x)


def _fact(n):
  if n != int(n) or n < 0:
    raise ValueError
  if n > 20000:
    raise ValueError
  return math.factorial(int(n))


def build_namespace():
  ns = {}
  for name in dir(math):
    if not name.startswith("_"):
      ns[name] = getattr(math, name)
  ns.update(
      pi=math.pi,
      e=math.e,
      tau=math.tau,
      inf=math.inf,
      nan=math.nan,
      phi=(1 + math.sqrt(5)) / 2,
      sin=_trig(math.sin, getattr(sp, "sin", None) if sp else None),
      cos=_trig(math.cos, getattr(sp, "cos", None) if sp else None),
      tan=_trig(math.tan, getattr(sp, "tan", None) if sp else None),
      asin=_inv_trig(math.asin, getattr(sp, "asin", None) if sp else None),
      acos=_inv_trig(math.acos, getattr(sp, "acos", None) if sp else None),
      atan=_inv_trig(math.atan, getattr(sp, "atan", None) if sp else None),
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
      pow=pow,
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
  if sp is not None:
    x, y, z, t = sp.symbols("x y z t")
    ns.update(
        x=x,
        y=y,
        z=z,
        t=t,
        diff=sp.diff,
        integrate=sp.integrate,
        solve=sp.solve,
        limit=sp.limit,
        simplify=sp.simplify,
        expand=sp.expand,
        factor=sp.factor,
        series=sp.series,
        oo=sp.oo,
    )
  return ns


NAMESPACE = build_namespace()
