"""Единый резолвер путей к ассетам и пользовательским директориям."""

import os
import sys

APP_NAME = "lucky-calc"
BASE_DIR = getattr(
    sys,
    "_MEIPASS",
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
)


def resource_path(relative_path: str) -> str:
  """Возвращает путь к ресурсу рядом с корнем проекта или внутри бандла."""
  return os.path.join(BASE_DIR, relative_path)


def asset_search_dirs() -> tuple[str, str]:
  """Возвращает кортеж директорий поиска ассетов по приоритету."""
  return (os.path.join(BASE_DIR, "assets"), BASE_DIR)


def find_asset(name: str) -> str | None:
  """Ищет файл ассета в папке assets/ и корне проекта."""
  for folder in asset_search_dirs():
    path = os.path.join(folder, name)
    if os.path.exists(path):
      return path
  return None


def config_dir() -> str:
  """Возвращает путь к директории конфигурации без её создания."""
  if sys.platform.startswith("win"):
    base = os.environ.get("APPDATA") or os.path.expanduser("~")
  elif sys.platform == "darwin":
    base = os.path.expanduser("~/Library/Application Support")
  else:
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
  return os.path.join(base, APP_NAME)


def cache_dir() -> str:
  """Возвращает путь к директории кэша без её создания."""
  if sys.platform.startswith("win"):
    base = os.environ.get("LOCALAPPDATA") or os.environ.get("APPDATA") or os.path.expanduser("~")
  elif sys.platform == "darwin":
    base = os.path.expanduser("~/Library/Caches")
  else:
    base = os.environ.get("XDG_CACHE_HOME") or os.path.expanduser("~/.cache")
  return os.path.join(base, APP_NAME)


def data_dir() -> str:
  """Возвращает путь к директории данных без её создания."""
  if sys.platform.startswith("win"):
    base = os.environ.get("LOCALAPPDATA") or os.environ.get("APPDATA") or os.path.expanduser("~")
  elif sys.platform == "darwin":
    base = os.path.expanduser("~/Library/Application Support")
  else:
    base = os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")
  return os.path.join(base, APP_NAME)
