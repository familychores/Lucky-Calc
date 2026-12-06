"""Модуль Конаты: ИИ-комментарии и офлайн-факты."""

from .ai import AI_MODEL, AI_URL, KONATA_SYSTEM, call_claude, load_api_key
from .facts import GENERIC_FACTS, konata_error, konata_offline

__all__ = [
    "AI_MODEL",
    "AI_URL",
    "GENERIC_FACTS",
    "KONATA_SYSTEM",
    "call_claude",
    "konata_error",
    "konata_offline",
    "load_api_key",
]
