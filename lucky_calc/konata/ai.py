"""Клиент ИИ для комментариев Конаты."""

import json
import os
import urllib.error
import urllib.request

from lucky_calc.paths import find_asset

AI_MODEL = "claude-haiku-5-5"
AI_URL = "https://api.anthropic.com/v1/messages"

KONATA_SYSTEM = (
    "Ты - Коната Идзуми из аниме Lucky Star: ленивая, ироничная девушка-геймер"
    " и отаку, любишь шутить и ничего не принимаешь всерьёз, но в математике"
    " соображаешь. Ты живёшь внутри калькулятора и комментируешь то, что"
    " посчитал пользователь. Расскажи ОДИН интересный и ТОЧНЫЙ факт о числе,"
    " формуле или функции из примера. Если не уверена в факте - лучше пошути,"
    " но не выдумывай. Говори по-русски, от первого лица, в женском роде, живо"
    " и коротко: максимум 2 предложения, до 200 символов. Без markdown, без"
    " списков, без кавычек вокруг реплики, только сама реплика."
)


def load_api_key():
  key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
  if key:
    return key
  path = find_asset("api_key.txt")
  if path:
    try:
      with open(path, encoding="utf-8-sig") as f:
        return f.readline().strip().strip("\"'").strip() or None
    except OSError:
      return None
  return None


def call_claude(key, user_text):
  body = json.dumps({
      "model": AI_MODEL,
      "max_tokens": 250,
      "system": KONATA_SYSTEM,
      "messages": [{"role": "user", "content": user_text}],
  }).encode("utf-8")
  req = urllib.request.Request(
      AI_URL,
      data=body,
      headers={
          "content-type": "application/json",
          "x-api-key": key,
          "anthropic-version": "2023-06-01",
      },
  )
  try:
    with urllib.request.urlopen(req, timeout=25) as resp:
      data = json.loads(resp.read().decode("utf-8"))
  except urllib.error.HTTPError as exc:
    try:
      msg = json.loads(exc.read().decode("utf-8"))["error"]["message"]
    except Exception:
      msg = exc.reason
    raise RuntimeError(f"HTTP {exc.code}: {msg}")
  except urllib.error.URLError as exc:
    raise RuntimeError(f"нет связи с сервером ({exc.reason})")
  text = "".join(
      b.get("text", "")
      for b in data.get("content", [])
      if b.get("type") == "text"
  ).strip()
  return text[:300]
