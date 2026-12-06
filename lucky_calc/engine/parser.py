"""Нормализация и безопасный AST-вычислитель выражений."""

import ast
import operator
import re

from .functions import NAMESPACE, SYMBOLIC_NAMES, ensure_symbolic, safe_pow

_MAX_EXPR_LEN = 1000
_MAX_AST_NODES = 300
_MAX_AST_DEPTH = 40

_IMPLICIT_VARS = frozenset({"pi", "e", "tau", "phi", "i", "j", "x", "y", "z", "t"})
_TOKEN_RE = re.compile(
    r"(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?|[A-Za-z_]\w*|\*\*|//|\s+|."
)

_BIN = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: safe_pow,
}
_UN = {ast.UAdd: operator.pos, ast.USub: operator.neg}


def safe_eval(expr, namespace=None):
  if len(expr) > _MAX_EXPR_LEN:
    raise ValueError("выражение слишком длинное")
  ns = NAMESPACE if namespace is None else namespace
  try:
    tree = ast.parse(expr, mode="eval")
  except RecursionError:
    raise ValueError("слишком большая вложенность скобок")

  nodes = 0

  def ev(node, depth=0):
    nonlocal nodes
    nodes += 1
    if nodes > _MAX_AST_NODES:
      raise ValueError("выражение слишком сложное")
    if depth > _MAX_AST_DEPTH:
      raise ValueError("слишком большая вложенность скобок")

    if isinstance(node, ast.Expression):
      return ev(node.body, depth)
    if isinstance(node, ast.Constant):
      if isinstance(node.value, bool) or not isinstance(node.value, (int, float, complex)):
        raise ValueError("недопустимое значение")
      return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _BIN:
      a, b = ev(node.left, depth + 1), ev(node.right, depth + 1)
      return _BIN[type(node.op)](a, b)
    if isinstance(node, ast.UnaryOp) and type(node.op) in _UN:
      return _UN[type(node.op)](ev(node.operand, depth + 1))
    if isinstance(node, ast.Name):
      if node.id not in ns and node.id in SYMBOLIC_NAMES:
        ensure_symbolic(ns)
      if node.id in ns:
        return ns[node.id]
      raise NameError(f"неизвестное имя: {node.id}")
    if isinstance(node, ast.Call):
      if not isinstance(node.func, ast.Name):
        raise ValueError("недопустимый вызов функции")
      if node.keywords:
        raise ValueError("именованные аргументы не поддерживаются")
      fn = ev(node.func, depth + 1)
      if not callable(fn):
        raise TypeError(f"{node.func.id}")
      args = [ev(a, depth + 1) for a in node.args]
      return fn(*args)
    if isinstance(node, (ast.List, ast.Tuple)):
      return [ev(e, depth + 1) for e in node.elts]
    raise ValueError("неподдерживаемая операция")

  return ev(tree)


def _needs_mul(prev, curr):
  prev_num = prev[0].isdigit() or prev[0] == "."
  curr_num = curr[0].isdigit() or curr[0] == "."
  curr_id = curr[0].isalpha() or curr[0] == "_"
  if prev_num and (curr_id or curr == "("):
    return True
  if prev == ")" and (curr_num or curr_id or curr == "("):
    return True
  if prev in _IMPLICIT_VARS and (curr == "(" or curr_num):
    return True
  return False


def _insert_implicit_mul(expr):
  out = []
  prev = None
  for tok in _TOKEN_RE.findall(expr):
    if tok.isspace():
      out.append(tok)
      continue
    if prev is not None and _needs_mul(prev, tok):
      out.append("*")
    out.append(tok)
    prev = tok
  return "".join(out)


def normalize(expr):
  for a, b in (
      ("×", "*"),
      ("÷", "/"),
      ("−", "-"),
      ("–", "-"),
      ("^", "**"),
      ("π", "pi"),
      ("√", "sqrt"),
      ("٫", "."),
  ):
    expr = expr.replace(a, b)
  missing = expr.count("(") - expr.count(")")
  if missing > 0:
    expr += ")" * missing
  return _insert_implicit_mul(expr.strip())
