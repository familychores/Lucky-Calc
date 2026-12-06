import math
import time
import unittest

from lucky_calc.konata import AI_MODEL, konata_error, konata_offline
from lucky_calc.konata.facts import _int_root, _is_prime


class KonataTests(unittest.TestCase):

  def test_prime_check(self):
    self.assertTrue(_is_prime(2))
    self.assertTrue(_is_prime(13))
    self.assertTrue(_is_prime(999999999989))
    self.assertFalse(_is_prime(0))
    self.assertFalse(_is_prime(1))
    self.assertFalse(_is_prime(561))
    self.assertFalse(_is_prime(999999999989 * 3))

  def test_int_root_large(self):
    self.assertEqual(_int_root(10**400, 2), 10**200)
    self.assertEqual(_int_root(27, 3), 3)
    self.assertEqual(_int_root(10**600, 3), 10**200)
    self.assertIsNone(_int_root(26, 3))
    self.assertIsNone(_int_root(-4, 2))

  def test_offline_facts_fast_and_safe(self):
    t0 = time.monotonic()
    r1 = konata_offline("10^30+1", str(10**30 + 1))
    r2 = konata_offline("fact(200)", str(math.factorial(200)))
    self.assertTrue(r1)
    self.assertTrue(r2)
    self.assertLess(time.monotonic() - t0, 0.2)
    self.assertIn("ноль", konata_error(ZeroDivisionError()).lower())
    self.assertEqual(AI_MODEL, "claude-haiku-5-5")


if __name__ == "__main__":
  unittest.main()
