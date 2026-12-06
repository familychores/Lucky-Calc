"""Единый менеджер звуковых эффектов и фоновой музыки."""

import sys

from .music import BackgroundMusic
from .sfx import Sounds


class AudioManager:
  """Объединяет управление звуками кнопок и фоновой музыкой."""

  def __init__(self, music_volume: float = 0.35, enable_music: bool = True):
    self.sounds = Sounds()
    self.music = None
    if enable_music:
      try:
        self.music = BackgroundMusic(volume=music_volume)
      except Exception:
        self.music = None

  @property
  def has_music(self) -> bool:
    return bool(self.music and self.music.backend)

  @property
  def music_playing(self) -> bool:
    return bool(self.music and self.music.playing)

  def play_sfx(self, kind: str) -> None:
    self.sounds.play(kind)

  def start_music(self) -> None:
    if self.has_music:
      self.music.start()

  def stop_music(self) -> None:
    if self.music:
      self.music.stop()

  def toggle_music(self) -> bool:
    if not self.music:
      return False
    return self.music.toggle()

  def poll_music(self) -> None:
    if self.music:
      self.music.poll()

  def close(self) -> None:
    self.stop_music()
    self.sounds.close()
    pg = sys.modules.get("pygame")
    if pg is not None:
      try:
        if pg.mixer.get_init():
          pg.mixer.quit()
      except Exception:
        pass
