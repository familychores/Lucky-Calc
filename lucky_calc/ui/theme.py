"""Тема оформления, раскладка кнопок и работа со шрифтами."""

from functools import lru_cache
import glob
import os
import sys

try:
  from PIL import Image, ImageFont
except ImportError:
  Image = None
  ImageFont = None

from lucky_calc.paths import asset_search_dirs

SS = 3

CROP_BOXES = {
    "basicButton.jpg": (0.10, 0.10, 0.90, 1.00),  # 499x400
    "exactButton.jpg": (0.18, 0.11, 0.83, 0.76),  # 553x554
}

BG = "#bfdcff"
CREAM = "#fff4df"
PINK = "#e8607a"
DARK = "#1f3a8a"
SOFT = "#5a78c8"


def hex_rgb(h):
  h = h.lstrip("#")
  return tuple(int(h[i : i + 2], 16) for i in (0, 2, 4))


CATEGORIES = {
    "num": (
        (255, 255, 255),
        0.10,
        (40, 80, 170),
        (90, 130, 200),
        (25, 45, 120),
    ),
    "fn": ((50, 110, 255), 0.40, (30, 60, 170), (70, 100, 190), (20, 40, 120)),
    "op": ((255, 110, 140), 0.40, (170, 40, 70), (190, 90, 120), (120, 20, 50)),
    "clr": ((255, 60, 60), 0.45, (150, 20, 30), (170, 70, 80), (110, 15, 25)),
    "eq": (
        (255, 255, 255),
        0.0,
        (225, 150, 30),
        (200, 120, 60),
        (140, 40, 70),
    ),
}

OPS = {"+", "−", "×", "÷", "x^y", "x²", "%", "mod"}
FUNCS = {
    "sin",
    "cos",
    "tan",
    "asin",
    "acos",
    "atan",
    "ln",
    "log",
    "√",
    "n!",
    "|x|",
    "π",
    "e",
    "Deg",
    "Rad",
}


def category(label, action):
  if action == "eq":
    return "eq"
  if action in ("clear", "back"):
    return "clr"
  if label in OPS:
    return "op"
  if label in FUNCS or action == "mode":
    return "fn"
  return "num"


LAYOUT = [
    [
        ("Deg", "mode", None),
        ("sin", "ins", "sin("),
        ("cos", "ins", "cos("),
        ("tan", "ins", "tan("),
        ("ln", "ins", "ln("),
        ("log", "ins", "log("),
    ],
    [
        ("asin", "ins", "asin("),
        ("acos", "ins", "acos("),
        ("atan", "ins", "atan("),
        ("√", "ins", "√("),
        ("x²", "ins", "^2"),
        ("x^y", "ins", "^"),
    ],
    [
        ("π", "ins", "π"),
        ("e", "ins", "e"),
        ("n!", "ins", "fact("),
        ("|x|", "ins", "abs("),
        ("(", "ins", "("),
        (")", "ins", ")"),
    ],
    [
        ("7", "ins", "7"),
        ("8", "ins", "8"),
        ("9", "ins", "9"),
        ("÷", "ins", "÷"),
        ("C", "clear", None),
        ("DEL", "back", None),
    ],
    [
        ("4", "ins", "4"),
        ("5", "ins", "5"),
        ("6", "ins", "6"),
        ("×", "ins", "×"),
        ("%", "ins", "/100"),
        ("mod", "ins", "%"),
    ],
    [
        ("1", "ins", "1"),
        ("2", "ins", "2"),
        ("3", "ins", "3"),
        ("−", "ins", "−"),
        ("Ans", "ans", None),
        (",", "ins", ","),
    ],
    [
        ("0", "ins", "0"),
        (".", "ins", "."),
        ("x", "ins", "x"),
        ("+", "ins", "+"),
        ("=", "eq", None, 2),
    ],
]

BTN_W, BTN_H = 92, 70
BASE_WIN_H = 1020


def compute_ui_scale(screen_h, dpi=96.0, override=None):
  if override is not None:
    return round(max(0.6, min(2.0, float(override))), 2)
  env = os.environ.get("LUCKY_CALC_SCALE", "").strip()
  if env:
    try:
      return round(max(0.6, min(2.0, float(env))), 2)
    except ValueError:
      pass
  scale = 1.0
  if dpi and dpi > 110:
    scale = min(1.5, dpi / 96.0)
  if screen_h and screen_h > 0:
    max_fit = (screen_h - 90) / BASE_WIN_H
    if scale > max_fit:
      scale = max(0.6, max_fit)
  return round(scale, 2)


def find_custom_font():
  for folder in asset_search_dirs():
    for pattern in (
        "font.ttf",
        "font.otf",
        "fonts/*.ttf",
        "*.ttf",
        "*.otf",
    ):
      hits = sorted(glob.glob(os.path.join(folder, pattern)))
      if hits:
        return hits[0]
  return None


CUSTOM_FONT = find_custom_font()
CUSTOM_FAMILY = None
_FONT_REGISTERED = False


def register_font():
  global CUSTOM_FAMILY, _FONT_REGISTERED
  if _FONT_REGISTERED or not CUSTOM_FONT or Image is None:
    return
  try:
    CUSTOM_FAMILY = ImageFont.truetype(CUSTOM_FONT, 20).getname()[0]
  except Exception:
    return
  if sys.platform.startswith("win"):
    try:
      import ctypes

      ctypes.windll.gdi32.AddFontResourceExW(CUSTOM_FONT, 0x10, 0)  # FR_PRIVATE
    except Exception:
      pass
  elif sys.platform.startswith("linux"):
    try:
      import ctypes
      import ctypes.util

      lib = ctypes.util.find_library("fontconfig") or "libfontconfig.so.1"
      fc = ctypes.CDLL(lib)
      fc.FcConfigAppFontAddFile.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
      fc.FcConfigAppFontAddFile.restype = ctypes.c_int
      fc.FcInit()
      fc.FcConfigAppFontAddFile(None, os.fsencode(CUSTOM_FONT))
    except Exception:
      pass
  _FONT_REGISTERED = True


def pick_tk_family(root):
  try:
    import tkinter.font as tkfont

    fams = set(tkfont.families(root))
  except Exception:
    return "Arial"
  if CUSTOM_FAMILY and CUSTOM_FAMILY in fams:
    return CUSTOM_FAMILY
  for f in (
      "Comic Relief",
      "Comic Sans MS",
      "Arial Rounded MT Bold",
      "Comfortaa",
      "Nunito",
      "Noto Sans",
      "DejaVu Sans",
      "Liberation Sans",
      "Ubuntu",
      "Cantarell",
      "Segoe UI",
      "Verdana",
      "Arial",
      "Sans",
  ):
    if f in fams:
      return f
  return "Arial"


_FALLBACK_FONTS = [
    "comicbd.ttf",
    "ARLRDBD.TTF",
    "segoeuib.ttf",
    "arialbd.ttf",
    "/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf",
    "/System/Library/Fonts/Supplemental/Comic Sans MS Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/dejavu-sans-fonts/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/noto/NotoSans-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
    "/usr/share/fonts/liberation/LiberationSans-Bold.ttf",
    "DejaVuSans-Bold.ttf",
]


@lru_cache(maxsize=64)
def get_font(size):
  for c in ([CUSTOM_FONT] if CUSTOM_FONT else []) + _FALLBACK_FONTS:
    try:
      return ImageFont.truetype(c, size)
    except OSError:
      continue
  try:
    return ImageFont.load_default(size=size)
  except TypeError:
    return ImageFont.load_default()
