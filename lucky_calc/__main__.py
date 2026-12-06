"""Точка входа CLI для Lucky Calc."""

import argparse
import multiprocessing

from lucky_calc import __version__
from lucky_calc.ui import run


def main(argv=None):
  multiprocessing.freeze_support()
  parser = argparse.ArgumentParser(
      prog="lucky-calc",
      description="Lucky Calc — научный калькулятор с Конатой",
  )
  parser.add_argument(
      "--no-music",
      action="store_true",
      help="запустить без фоновой музыки",
  )
  parser.add_argument(
      "--scale",
      type=float,
      default=None,
      help="масштаб интерфейса (например 0.85 или 1.25)",
  )
  parser.add_argument(
      "--version",
      action="version",
      version=f"Lucky Calc {__version__}",
  )
  args = parser.parse_args(argv)
  run(enable_music=not args.no_music, scale=args.scale)


if __name__ == "__main__":
  main()
