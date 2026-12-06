"""Нормализация и безопасный AST-вычислитель выражений."""

import ast
import operator

from .functions import NAMESPACE

_BIN = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}
_UN = {ast.UAdd: operator.pos, ast.USub: operator.neg}


def safe_eval(expr, namespace=None):
  ns = NAMESPACE if namespace is None else namespace
  tree = ast.parse(expr, mode="eval")

  def ev(node):
    if isinstance(node, ast.Expression):
      return ev(node.body)
    if isinstance(node, ast.Constant):
      if isinstance(node.value, (int, float, complex)):
        return node.value
      raise ValueError
    if isinstance(node, ast.BinOp) and type(node.op) in _BIN:
      a, b = ev(node.left), ev(node.right)
      if isinstance(node.op, ast.Pow):
        try:
          if abs(b) > 100000 and abs(a) > 1:
            raise ValueError
        except TypeError:
          pass
      return _BIN[type(node.op)](a, b)
    if isinstance(node, ast.UnaryOp) and type(node.op) in _UN:
      return _UN[type(node.op)](ev(node.operand))
    if isinstance(node, ast.Name):
      if node.id in ns:
        return ns[node.id]
      raise NameError(f"неизвестное имя: {node.id}")
    if isinstance(node, ast.Call):
      if not isinstance(node.func, ast.Name):
        raise ValueError
      fn = ev(node.func)
      if not callable(fn):
        raise TypeError(f"{node.func.id}")
      args = [ev(a) for a in node.args]
      kwargs = {k.arg: ev(k.value) for k in node.keywords if k.arg}
      return fn(*args, **kwargs)
    if isinstance(node, (ast.List, ast.Tuple)):
      return [ev(e) for e in node.elts]
    raise ValueError

  return ev(tree)


def normalize(expr):
  for a, b in (
      ("×", "*"),
      ("÷", "/"),
      ("−", "-"),
      ("–", "-"),
      ("^", "**"),
      ("π", "pi"),
      ("√", "sqrt"),
      (",", ","),
      ("٫", "."),
  ):
    expr = expr.replace(a, b)
  missing = expr.count("(") - expr.count(")")
  if missing > 0:
    expr += ")" * missing
  return expr.strip()
