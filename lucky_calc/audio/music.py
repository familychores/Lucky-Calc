#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Фоновая музыка с бесконечным повтором (луп).

Как модуль:
    from lucky_calc.audio.music import BackgroundMusic
    bgm = BackgroundMusic(volume=0.35)   # файл ищется в assets/ автоматически
    bgm.start()
    bgm.toggle()                         # вкл/выкл
    bgm.set_volume(0.5)                  # 0.0 ... 1.0
    bgm.stop()

Как отдельная программа:
    python music.py
    python music.py "путь/к/треку.mp3" --volume 0.5

Способы воспроизведения (первый рабочий):
    Windows: pygame (честный бесконечный повтор) -> встроенный MCI
    macOS:   afplay -> pygame
    Linux:   pygame -> ffplay / mpg123 / mpv / cvlc
"""

import atexit
import glob
import os
import shutil
import subprocess
import sys
import threading
import time

from lucky_calc.paths import asset_search_dirs, resource_path  # noqa: F401

ALIAS = "luckycalc_bgm"
DEFAULT_TRACK = "Konata no Theme, (Futsu Version).mp3"


def find_track():
    """Ищет трек: сначала родной файл, потом любой mp3 (кроме звуков кнопок)."""
    for folder in asset_search_dirs():
        p = os.path.join(folder, DEFAULT_TRACK)
        if os.path.exists(p):
            return p
    for folder in asset_search_dirs():
        for p in sorted(glob.glob(os.path.join(folder, "*.mp3"))):
            if not p.lower().endswith("fx.mp3"):
                return p
    return None


class BackgroundMusic:
    def __init__(self, path=None, volume=0.35):
        self.path = path or find_track()
        self.volume = max(0.0, min(1.0, float(volume)))
        self.backend = None
        self.error = None
        self.playing = False
        self._stop = threading.Event()
        self._lock = threading.Lock()
        self._thread = None
        self._proc = None
        self._send = None
        self._cmd = None
        self._player_name = None

        if not self.path or not os.path.exists(self.path):
            self.error = "музыкальный файл не найден"
            print("Музыка выключена:", self.error)
            return

        if sys.platform.startswith("win"):
            order = ["pygame", "mci"]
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
        if not self.backend:
            self.error = "; ".join(errors)
            print("Музыка выключена:", self.error,
                  "\nПопробуйте: pip install pygame")
        atexit.register(self.stop)

    # --- инициализация бэкендов -------------------------------------------
    def _init_mci(self):
        import ctypes
        send = ctypes.windll.winmm.mciSendStringW
        send.argtypes = [ctypes.c_wchar_p, ctypes.c_wchar_p,
                         ctypes.c_uint, ctypes.c_void_p]
        send(f"close {ALIAS}", None, 0, None)
        rc = send(f'open "{self.path}" type mpegvideo alias {ALIAS}', None, 0, None)
        if rc != 0:
            raise RuntimeError(f"MCI ошибка {rc}")
        self._send = send
        self._buf = ctypes.create_unicode_buffer(64)

    def _init_pygame(self):
        import pygame
        if not pygame.mixer.get_init():
            pygame.mixer.pre_init(44100, -16, 2, 512)
            pygame.mixer.init()
        if not pygame.mixer.get_init():
            raise RuntimeError("аудиоустройство не найдено")
        pygame.mixer.music.load(self.path)
        self._pg = pygame

    def _init_afplay(self):
        exe = shutil.which("afplay")
        if not exe:
            raise RuntimeError("afplay не найден")
        self._player_name = "afplay"
        self._cmd = [exe]

    def _init_player(self):
        for exe, args in (("ffplay", ["-nodisp", "-autoexit", "-loglevel", "quiet"]),
                          ("mpg123", ["-q"]),
                          ("mpv", ["--no-video", "--really-quiet"]),
                          ("cvlc", ["--play-and-exit", "-q"])):
            path = shutil.which(exe)
            if path:
                self._player_name = exe
                self._cmd = [path] + args
                return
        raise RuntimeError("не найден ни один mp3-плеер")

    def _build_player_cmd(self):
        if self._player_name == "ffplay":
            return self._cmd + ["-volume", str(int(self.volume * 100)), "-i", self.path]
        if self._player_name == "mpv":
            return self._cmd + [f"--volume={int(self.volume * 100)}", "--", self.path]
        if self._player_name == "mpg123":
            return self._cmd + ["-f", str(int(self.volume * 32768)), "--", self.path]
        if self._player_name == "cvlc":
            return self._cmd + [f"--gain={self.volume:.2f}", "--", self.path]
        if self._player_name == "afplay":
            return self._cmd + ["-v", f"{self.volume:.2f}", "--", self.path]
        return self._cmd + ["--", self.path]

    # --- управление -------------------------------------------------------
    def start(self):
        if not self.backend or self.playing:
            return
        self._stop.clear()
        try:
            if self.backend == "mci":
                self._send(f"setaudio {ALIAS} volume to {int(self.volume * 1000)}",
                           None, 0, None)
                # просим повтор у самой системы; если не поддерживается - играем
                # один раз, а poll() перезапустит трек, когда он закончится
                if self._send(f"play {ALIAS} from 0 repeat", None, 0, None) != 0:
                    self._send(f"play {ALIAS} from 0", None, 0, None)
            elif self.backend == "pygame":
                self._pg.mixer.music.set_volume(self.volume)
                self._pg.mixer.music.play(loops=-1)
            else:
                self._thread = threading.Thread(target=self._player_loop, daemon=True)
                self._thread.start()
            self.playing = True
        except Exception as exc:
            self.error = str(exc)
            print("Ошибка запуска музыки:", exc)

    def stop(self):
        if not self.backend or not self.playing:
            return
        self._stop.set()
        self.playing = False
        try:
            if self.backend == "mci":
                self._send(f"stop {ALIAS}", None, 0, None)
                self._send(f"seek {ALIAS} to start", None, 0, None)
            elif self.backend == "pygame":
                self._pg.mixer.music.stop()
            else:
                with self._lock:
                    proc = self._proc
                    self._proc = None
                if proc is not None and proc.poll() is None:
                    proc.terminate()
                    try:
                        proc.wait(timeout=1.0)
                    except subprocess.TimeoutExpired:
                        proc.kill()
                        proc.wait()
        except Exception:
            pass

    def toggle(self):
        if self.playing:
            self.stop()
        else:
            self.start()
        return self.playing

    def set_volume(self, v):
        self.volume = max(0.0, min(1.0, float(v)))
        try:
            if self.backend == "mci":
                self._send(f"setaudio {ALIAS} volume to {int(self.volume * 1000)}",
                           None, 0, None)
            elif self.backend == "pygame":
                self._pg.mixer.music.set_volume(self.volume)
        except Exception:
            pass  # у внешних плееров громкость меняется только на следующем круге

    # --- луп для Windows MCI -------------------------------------------------
    def poll(self):
        """
        Для встроенного проигрывателя Windows: если трек доиграл - запускает заново.
        Вызывать из ГЛАВНОГО потока, примерно 5 раз в секунду (MCI не любит
        команды из других потоков). Для остальных способов ничего не делает.
        """
        if self.backend != "mci" or not self.playing:
            return
        try:
            self._send(f"status {ALIAS} mode", self._buf, 64, None)
            if self._buf.value == "stopped":
                self._send(f"play {ALIAS} from 0", None, 0, None)
        except Exception:
            pass

    # --- луп для внешних плееров ---------------------------------------------
    def _player_loop(self):
        quick_fails = 0
        while not self._stop.is_set():
            t0 = time.time()
            try:
                proc = subprocess.Popen(
                    self._build_player_cmd(),
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                with self._lock:
                    if self._stop.is_set():
                        proc.terminate()
                    self._proc = proc
                proc.wait()
                with self._lock:
                    if self._proc is proc:
                        self._proc = None
            except Exception as exc:
                self.error = str(exc)
                break
            if time.time() - t0 < 1.0:  # плеер сразу вылетает (нет звука?) - не крутимся вхолостую
                quick_fails += 1
                if quick_fails >= 3:
                    self.error = "плеер завершается сразу после запуска"
                    self.playing = False
                    break
                time.sleep(1)
            else:
                quick_fails = 0


def main():
    import argparse
    ap = argparse.ArgumentParser(description="Фоновая музыка с повтором")
    ap.add_argument("track", nargs="?", help="путь к mp3 (по умолчанию - из assets)")
    ap.add_argument("--volume", type=float, default=0.5, help="громкость 0..1")
    args = ap.parse_args()
    bgm = BackgroundMusic(args.track, args.volume)
    if not bgm.backend:
        sys.exit(1)
    bgm.start()
    print(f"Играет: {os.path.basename(bgm.path)} (повтор бесконечный, способ: {bgm.backend})")
    print("Остановить: Ctrl+C")
    try:
        while True:
            bgm.poll()
            time.sleep(0.15)
    except KeyboardInterrupt:
        bgm.stop()
        print("\nМузыка остановлена.")
