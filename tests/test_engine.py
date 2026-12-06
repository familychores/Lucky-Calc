import math
import subprocess
import sys
import unittest

from lucky_calc.engine import State, calculate, format_result, normalize, safe_eval


class EngineTests(unittest.TestCase):

  def setUp(self):
    State.degrees = True

  def test_pow_and_factorial_limits(self):
    for bad in (
        "pow(9, 99999999)",
        "(2**900)**100000",
        "pow(2, 3.0, 5)",
        "fact(-1)",
        "fact(5001)",
    ):
      with self.assertRaises(ValueError):
        safe_eval(bad)
    self.assertEqual(safe_eval("pow(2, 10)"), 1024)
    self.assertEqual(safe_eval("pow(2, 10, 1000)"), 24)
    self.assertEqual(safe_eval("fact(5)"), 120)

  def test_ast_limits_and_kwargs(self):
    for bad in (
        "1+" * 500 + "1",
        "1+" * 50 + "1",
        "-(" * 45 + "1" + ")" * 45,
        "round(1.23, ndigits=1)",
        "True",
        "'abc'",
    ):
      with self.assertRaises(ValueError):
        safe_eval(bad)
    self.assertEqual(safe_eval("round(1.23, 1)"), 1.2)

  def test_implicit_multiplication_and_complex(self):
    self.assertEqual(calculate("2(3+4)"), "14")
    self.assertEqual(calculate("(2+3)(4+5)"), "45")
    self.assertEqual(calculate("2sin(30)"), "1")
    self.assertEqual(calculate("1 + 2i + 3"), "4 + 2i")
    self.assertEqual(calculate("3i^2"), "-3")
    self.assertEqual(calculate("1e-5"), "1e-05")
    self.assertEqual(calculate("log10(100)"), "2")
    self.assertAlmostEqual(float(calculate("2π")), 2 * math.pi, places=10)
    self.assertAlmostEqual(float(calculate("2e")), 2 * math.e, places=10)
    self.assertEqual(normalize("atan2(1, 1)"), "atan2(1, 1)")

  def test_formatting_and_trig_zero(self):
    self.assertEqual(calculate("10^-15"), "1e-15")
    self.assertEqual(calculate("sin(180)"), "0")
    self.assertEqual(calculate("cos(90)"), "0")
    self.assertEqual(format_result(10**40 - 1), str(10**40 - 1))
    self.assertEqual(format_result(10**40), "1e+40")
    self.assertEqual(format_result(-10**50), "-1e+50")
    self.assertTrue(calculate("fact(200)").startswith("7.88657867"))
    self.assertIn("e+", calculate("fact(2000)"))
    self.assertIn("e+3010", calculate("2^10000"))
    self.assertEqual(format_result(1e-20 + 2e-20j), "1e-20 + 2e-20i")

  def test_symbolic_and_timeout(self):
    self.assertEqual(calculate("diff(2x^2, x)"), "4*x")
    self.assertEqual(calculate("solve(x^2 - 4, x)"), "[-2, 2]")
    with self.assertRaises(TimeoutError):
      calculate("integrate(sin(x^3), x)", timeout=0.05)

  def test_lazy_sympy_import(self):
    code = (
        "import sys; from lucky_calc.engine import calculate; "
        "assert calculate('2+2') == '4'; "
        "assert 'sympy' not in sys.modules; "
        "assert calculate('x + x') == '2*x'; "
        "assert 'sympy' in sys.modules"
    )
    res = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    self.assertEqual(res.returncode, 0, res.stderr)


if __name__ == "__main__":
  unittest.main()
