"""Звуковые эффекты нажатия кнопок."""

import atexit
import os
import subprocess
import sys

from lucky_calc.paths import find_asset


class Sounds:

  def __init__(self):
    self.backend = None
    self._cmd = None
    self._player_name = None
    self._send = None
    self._sounds = {}
    self._procs = []
    self.paths = {
        "basic": find_asset("basicButtonFx.mp3"),
        "exact": find_asset("exactButtonFx.mp3"),
    }
    missing = [
        n
        for n, k in (("basicButtonFx.mp3", "basic"), ("exactButtonFx.mp3", "exact"))
        if self.paths[k] is None
    ]
    if missing:
      self.status = "Звук выключен: не найден файл " + ", ".join(missing)
      print(self.status)
      return

    if sys.platform.startswith("win"):
      order = ["mci", "pygame"]
    elif sys.platform == "darwin":
      order = ["afplay", "pygame"]
    else:
      order = ["pygame", "player"]

    errors = []
    for name in order:
      try:
        getattr(self, "_init_" + name)()
        self.backend = name
        break
      except Exception as exc:
        errors.append(f"{name}: {exc}")
    if self.backend:
      self.status = f"Звук включён ({self.backend})"
    else:
      self.status = (
          "Звук выключен - "
          + "; ".join(errors)
          + ".  Попробуйте: pip install pygame"
      )
      print(self.status)
    atexit.register(self.close)

  def _init_mci(self):
    import ctypes

    send = ctypes.windll.winmm.mciSendStringW
    send.argtypes = [
        ctypes.c_wchar_p,
        ctypes.c_wchar_p,
        ctypes.c_uint,
        ctypes.c_void_p,
    ]
    for kind, path in self.paths.items():
      alias = "luckycalc_" + kind
      send(f"close {alias}", None, 0, None)
      rc = send(f'open "{path}" type mpegvideo alias {alias}', None, 0, None)
      if rc != 0:
        raise RuntimeError(
            f"MCI ошибка {rc} при открытии {os.path.basename(path)}"
        )
    self._send = send

  def _init_pygame(self):
    import pygame

    if not pygame.mixer.get_init():
      pygame.mixer.pre_init(44100, -16, 2, 512)
      pygame.mixer.init()
    if not pygame.mixer.get_init():
      raise RuntimeError("аудиоустройство не найдено")
    for kind, path in self.paths.items():
      snd = pygame.mixer.Sound(path)
      snd.set_volume(1.0)
      self._sounds[kind] = snd

  def _init_afplay(self):
    import shutil

    exe = shutil.which("afplay")
    if not exe:
      raise RuntimeError("afplay не найден")
    self._player_name = "afplay"
    self._cmd = [exe]

  def _init_player(self):
    import shutil

    for exe, args in (
        ("ffplay", ["-nodisp", "-autoexit", "-loglevel", "quiet"]),
        ("mpg123", ["-q"]),
        ("mpv", ["--no-video", "--really-quiet"]),
        ("cvlc", ["--play-and-exit", "-q"]),
    ):
      path = shutil.which(exe)
      if path:
        self._player_name = exe
        self._cmd = [path] + args
        return
    raise RuntimeError("не найден ни один mp3-плеер")

  def _build_cmd(self, path):
    if self._player_name == "ffplay":
      return self._cmd + ["-i", path]
    return self._cmd + ["--", path]

  def play(self, kind):
    try:
      if self.backend == "mci":
        self._send(f"play luckycalc_{kind} from 0", None, 0, None)
      elif self.backend == "pygame":
        self._sounds[kind].play()
      elif self.backend in ("afplay", "player"):
        self._procs = [p for p in self._procs if p.poll() is None]
        if len(self._procs) >= 4:
          old = self._procs.pop(0)
          try:
            old.terminate()
          except Exception:
            pass
        proc = subprocess.Popen(
            self._build_cmd(self.paths[kind]),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        self._procs.append(proc)
    except Exception as exc:
      print("Ошибка воспроизведения:", exc)

  def close(self):
    for proc in self._procs:
      if proc.poll() is None:
        try:
          proc.terminate()
          proc.wait(timeout=0.5)
        except subprocess.TimeoutExpired:
          proc.kill()
          proc.wait()
        except Exception:
          pass
    self._procs.clear()
