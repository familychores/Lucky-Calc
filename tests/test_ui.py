import os
import types
import unittest

from PIL import Image

from lucky_calc.paths import asset_search_dirs
from lucky_calc.ui.theme import compute_ui_scale, pick_tk_family, register_font

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class UITests(unittest.TestCase):

  def test_compute_ui_scale(self):
    s768 = compute_ui_scale(768)
    self.assertGreaterEqual(s768, 0.6)
    self.assertLessEqual(s768, 0.7)
    self.assertLessEqual(compute_ui_scale(1080), 1.0)
    self.assertEqual(compute_ui_scale(1728), 1.0)
    self.assertEqual(compute_ui_scale(1080, override=1.25), 1.25)
    self.assertEqual(compute_ui_scale(2160, dpi=144.0), 1.5)

    old = os.environ.get("LUCKY_CALC_SCALE")
    try:
      os.environ["LUCKY_CALC_SCALE"] = "0.9"
      self.assertEqual(compute_ui_scale(1728), 0.9)
    finally:
      if old is None:
        os.environ.pop("LUCKY_CALC_SCALE", None)
      else:
        os.environ["LUCKY_CALC_SCALE"] = old

  def test_assets_env_override(self):
    old = os.environ.get("LUCKY_CALC_ASSETS_DIR")
    try:
      os.environ["LUCKY_CALC_ASSETS_DIR"] = "/tmp/lucky-assets-test"
      dirs = asset_search_dirs()
      self.assertEqual(dirs[0], "/tmp/lucky-assets-test")
    finally:
      if old is None:
        os.environ.pop("LUCKY_CALC_ASSETS_DIR", None)
      else:
        os.environ["LUCKY_CALC_ASSETS_DIR"] = old

  def test_linux_packaging_files(self):
    required = (
        "packaging/linux/lucky-calc.desktop",
        "packaging/linux/io.github.dezaetterg.LuckyCalc.metainfo.xml",
        "packaging/linux/install.sh",
        "packaging/linux/uninstall.sh",
        "packaging/arch/PKGBUILD",
        "packaging/deb/build-deb.sh",
        "packaging/rpm/lucky-calc.spec",
        "packaging/appimage/build-appimage.sh",
    )
    for rel in required:
      self.assertTrue(os.path.isfile(os.path.join(ROOT, rel)), rel)
    for size in (48, 128, 256):
      icon_path = os.path.join(
          ROOT, f"packaging/linux/icons/{size}x{size}/lucky-calc.png"
      )
      self.assertTrue(os.path.isfile(icon_path), icon_path)
      with Image.open(icon_path) as im:
        self.assertEqual(im.size, (size, size))
        self.assertEqual(im.mode, "RGBA")

  @unittest.skipUnless(
      os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"),
      "display required",
  )
  def test_live_tk_font_scale_and_cyrillic_shortcuts(self):
    import tkinter as tk
    from lucky_calc.ui import CalculatorApp

    register_font()
    root = tk.Tk(className="lucky-calc")
    root.withdraw()
    self.assertEqual(pick_tk_family(root), "Comic Relief")
    app = CalculatorApp(
        root, enable_music=False, scale=compute_ui_scale(768)
    )
    root.update_idletasks()
    self.assertLess(root.winfo_reqheight(), 720)
    app.entry.insert(0, "123")
    for ks in ("Cyrillic_ef", "Cyrillic_es", "Cyrillic_che", "Cyrillic_em"):
      res = app._on_ctrl_key(types.SimpleNamespace(keysym=ks))
      self.assertEqual(res, "break")
    app.on_close()


if __name__ == "__main__":
  unittest.main()
