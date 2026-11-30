#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
import os
import sys


def resource_path(relative_path: str) -> str:

  base_path = getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))
  return os.path.join(base_path, relative_path)
Инженерный (профмат) калькулятор с картинками-текстурами на кнопках и звуками.

Файлы рядом со скриптом (или в папке assets/):
    basicButton.jpg   - текстура обычных кнопок
    exactButton.jpg   - текстура кнопки "="
    basicButtonFx.mp3 - звук обычных кнопок
    exactButtonFx.mp3 - звук кнопки "="

Установка:
    pip install pillow pygame
    pip install sympy          # необязательно: производные, интегралы, уравнения
    pip install pyinstaller
Запуск:
    python calculator.py

Шрифт: assets/font.ttf (можно заменить на любой свой .ttf).

Музыка: music.py крутит assets/Konata_no_Theme___Futsu_Version_.mp3 по кругу
(кнопка-нота в шапке включает и выключает).

Коната (ИИ-комментатор): положите ключ Anthropic API в файл api_key.txt рядом со
скриптом (или в переменную ANTHROPIC_API_KEY). Без ключа она работает офлайн.
"""

import ast
import cmath
import json
import math
import operator
import os
import queue
import random
import re
import statistics
import sys
import threading
import urllib.error
import urllib.request
from fractions import Fraction
from decimal import Decimal  # noqa: F401  (доступно в выражениях как Decimal)

try:
    import tkinter as tk
except ImportError:  # на сервере без GUI можно тестировать только движок
    tk = None

try:
    from PIL import Image, ImageDraw, ImageEnhance, ImageFont
except ImportError:
    Image = None

try:
    from PIL import ImageTk
except ImportError:  # нет tkinter-поддержки в Pillow (нужна только для окна)
    ImageTk = None

try:
    import sympy as sp
except ImportError:
    sp = None

try:
    from music import BackgroundMusic  # фоновая музыка (music.py рядом)
except Exception:
    BackgroundMusic = None

# ----------------------------------------------------------------------------
# Пути к ресурсам
# ----------------------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def find_asset(name):
    for folder in (BASE_DIR, os.path.join(BASE_DIR, "assets")):
        path = os.path.join(folder, name)
        if os.path.exists(path):
            return path
    return None


# Какую часть картинки «вырезать» (доли ширины/высоты: left, top, right, bottom).
# Берётся лицо персонажа, чтобы на кнопке была видна мордочка, а не фон.
CROP_BOXES = {
    "basicButton.jpg": (0.10, 0.10, 0.90, 1.00),   # 499x400 -> центр лица
    "exactButton.jpg": (0.18, 0.11, 0.83, 0.76),   # 553x554 -> лицо с рукой
}

# ----------------------------------------------------------------------------
# Математический движок
# ----------------------------------------------------------------------------


class State:
    degrees = True  # True - градусы, False - радианы


def _is_sym(x):
    return sp is not None and isinstance(x, sp.Basic)


def _to_rad(x):
    return math.radians(x) if State.degrees else x


def _from_rad(x):
    return math.degrees(x) if State.degrees else x


def _trig(real_fn, sym_fn):
    def f(x):
        if _is_sym(x):
            return sym_fn(x)
        return real_fn(_to_rad(x))
    return f


def _inv_trig(real_fn, sym_fn):
    def f(x):
        if _is_sym(x):
            return sym_fn(x)
        return _from_rad(real_fn(x))
    return f


def _sqrt(x):
    if _is_sym(x):
        return sp.sqrt(x)
    if isinstance(x, complex) or x < 0:
        r = cmath.sqrt(x)
        return r.real if r.imag == 0 else r
    return math.sqrt(x)


def _ln(x):
    if _is_sym(x):
        return sp.log(x)
    if isinstance(x, complex) or x < 0:
        return cmath.log(x)
    return math.log(x)


def _log(x, base=10):
    if _is_sym(x):
        return sp.log(x, base)
    return _ln(x) / _ln(base)


def _exp(x):
    return sp.exp(x) if _is_sym(x) else math.exp(x)


def _fact(n):
    if n != int(n) or n < 0:
        raise ValueError("факториал определён для целых n >= 0")
    if n > 20000:
        raise ValueError("слишком большое число для факториала")
    return math.factorial(int(n))


def build_namespace():
    ns = {}
    # всё публичное из math
    for name in dir(math):
        if not name.startswith("_"):
            ns[name] = getattr(math, name)
    ns.update(
        pi=math.pi, e=math.e, tau=math.tau, inf=math.inf, nan=math.nan,
        phi=(1 + math.sqrt(5)) / 2,
        sin=_trig(math.sin, getattr(sp, "sin", None) if sp else None),
        cos=_trig(math.cos, getattr(sp, "cos", None) if sp else None),
        tan=_trig(math.tan, getattr(sp, "tan", None) if sp else None),
        asin=_inv_trig(math.asin, getattr(sp, "asin", None) if sp else None),
        acos=_inv_trig(math.acos, getattr(sp, "acos", None) if sp else None),
        atan=_inv_trig(math.atan, getattr(sp, "atan", None) if sp else None),
        sqrt=_sqrt, ln=_ln, log=_log, exp=_exp, fact=_fact,
        abs=abs, round=round, min=min, max=max, sum=sum, pow=pow, divmod=divmod,
        Fraction=Fraction, Decimal=Decimal,
        # комплексные
        csqrt=cmath.sqrt, cexp=cmath.exp, clog=cmath.log, phase=cmath.phase,
        polar=cmath.polar, rect=cmath.rect,
        # статистика
        mean=statistics.mean, median=statistics.median, mode=statistics.mode,
        stdev=statistics.stdev, pstdev=statistics.pstdev,
        variance=statistics.variance, pvariance=statistics.pvariance,
        # случайные числа
        rand=random.random, randint=random.randint,
        # градусы <-> радианы всегда доступны явно
        deg=math.degrees, rad=math.radians,
    )
    if sp is not None:
        x, y, z, t = sp.symbols("x y z t")
        ns.update(
            x=x, y=y, z=z, t=t,
            diff=sp.diff, integrate=sp.integrate, solve=sp.solve,
            limit=sp.limit, simplify=sp.simplify, expand=sp.expand,
            factor=sp.factor, series=sp.series, oo=sp.oo,
        )
    return ns


NAMESPACE = build_namespace()

_BIN = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
    ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod, ast.Pow: operator.pow,
}
_UN = {ast.UAdd: operator.pos, ast.USub: operator.neg}


def safe_eval(expr, namespace=None):
    """Безопасное вычисление выражения (без eval/exec и без атрибутов)."""
    ns = NAMESPACE if namespace is None else namespace
    tree = ast.parse(expr, mode="eval")

    def ev(node):
        if isinstance(node, ast.Expression):
            return ev(node.body)
        if isinstance(node, ast.Constant):
            if isinstance(node.value, (int, float, complex)):
                return node.value
            raise ValueError("недопустимая константа")
        if isinstance(node, ast.BinOp) and type(node.op) in _BIN:
            a, b = ev(node.left), ev(node.right)
            if isinstance(node.op, ast.Pow):
                try:
                    if abs(b) > 100000 and abs(a) > 1:
                        raise ValueError("слишком большая степень")
                except TypeError:
                    pass
            return _BIN[type(node.op)](a, b)
        if isinstance(node, ast.UnaryOp) and type(node.op) in _UN:
            return _UN[type(node.op)](ev(node.operand))
        if isinstance(node, ast.Name):
            if node.id in ns:
                return ns[node.id]
            raise NameError(f"неизвестное имя: {node.id}")
        if isinstance(node, ast.Call):
            if not isinstance(node.func, ast.Name):
                raise ValueError("разрешены только простые функции")
            fn = ev(node.func)
            if not callable(fn):
                raise TypeError(f"{node.func.id} - не функция")
            args = [ev(a) for a in node.args]
            kwargs = {k.arg: ev(k.value) for k in node.keywords if k.arg}
            return fn(*args, **kwargs)
        if isinstance(node, (ast.List, ast.Tuple)):
            return [ev(e) for e in node.elts]
        raise ValueError("недопустимое выражение")

    return ev(tree)


def normalize(expr):
    """Превращает «красивую» запись в python-выражение."""
    for a, b in (("×", "*"), ("÷", "/"), ("−", "-"), ("–", "-"), ("^", "**"),
                 ("π", "pi"), ("√", "sqrt"), (",", ","), ("٫", ".")):
        expr = expr.replace(a, b)
    # автозакрытие скобок
    missing = expr.count("(") - expr.count(")")
    if missing > 0:
        expr += ")" * missing
    return expr.strip()


def format_result(v):
    if isinstance(v, bool):
        return str(v)
    if isinstance(v, int):
        s = str(v)
        return s if len(s) <= 40 else f"{v:.15e}"
    if isinstance(v, float):
        if math.isnan(v) or math.isinf(v):
            return str(v)
        if abs(v) < 1e-12:
            return "0"
        if v == int(v) and abs(v) < 1e15:
            return str(int(v))
        return f"{v:.12g}"
    if isinstance(v, complex):
        re = 0 if abs(v.real) < 1e-12 else v.real
        im = 0 if abs(v.imag) < 1e-12 else v.imag
        if im == 0:
            return format_result(float(re))
        sign = "+" if im >= 0 else "−"
        return f"{format_result(float(re))} {sign} {format_result(abs(float(im)))}i"
    if isinstance(v, (list, tuple)):
        return "[" + ", ".join(format_result(i) for i in v) + "]"
    return str(v)


def calculate(expr):
    return format_result(safe_eval(normalize(expr)))


# ----------------------------------------------------------------------------
# Звук (несколько способов, чтобы точно заработал)
# ----------------------------------------------------------------------------
class Sounds:
    """
    Порядок попыток:
      Windows: встроенный MCI (без установки чего-либо) -> pygame
      macOS:   afplay -> pygame
      Linux:   pygame -> ffplay/mpg123/mpv
    Причина, если звука нет, показывается внизу окна.
    """

    def __init__(self):
        self.backend = None
        self._cmd = None
        self._send = None
        self._sounds = {}
        self.paths = {"basic": find_asset("basicButtonFx.mp3"),
                      "exact": find_asset("exactButtonFx.mp3")}
        missing = [n for n, k in (("basicButtonFx.mp3", "basic"),
                                  ("exactButtonFx.mp3", "exact"))
                   if self.paths[k] is None]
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
            self.status = ("Звук выключен - " + "; ".join(errors) +
                           ".  Попробуйте: pip install pygame")
            print(self.status)

    # --- Windows MCI -------------------------------------------------------
    def _init_mci(self):
        import ctypes
        send = ctypes.windll.winmm.mciSendStringW
        send.argtypes = [ctypes.c_wchar_p, ctypes.c_wchar_p,
                         ctypes.c_uint, ctypes.c_void_p]
        for kind, path in self.paths.items():
            alias = "luckycalc_" + kind
            send(f"close {alias}", None, 0, None)
            rc = send(f'open "{path}" type mpegvideo alias {alias}', None, 0, None)
            if rc != 0:
                raise RuntimeError(f"MCI ошибка {rc} при открытии {os.path.basename(path)}")
        self._send = send

    # --- pygame ------------------------------------------------------------
    def _init_pygame(self):
        import pygame
        pygame.mixer.pre_init(44100, -16, 2, 512)
        pygame.mixer.init()
        if not pygame.mixer.get_init():
            raise RuntimeError("аудиоустройство не найдено")
        for kind, path in self.paths.items():
            snd = pygame.mixer.Sound(path)
            snd.set_volume(1.0)
            self._sounds[kind] = snd

    # --- macOS / Linux: внешний плеер ---------------------------------------
    def _init_afplay(self):
        import shutil
        exe = shutil.which("afplay")
        if not exe:
            raise RuntimeError("afplay не найден")
        self._cmd = [exe]

    def _init_player(self):
        import shutil
        for exe, args in (("ffplay", ["-nodisp", "-autoexit", "-loglevel", "quiet"]),
                          ("mpg123", ["-q"]),
                          ("mpv", ["--no-video", "--really-quiet"]),
                          ("cvlc", ["--play-and-exit", "-q"])):
            path = shutil.which(exe)
            if path:
                self._cmd = [path] + args
                return
        raise RuntimeError("не найден ни один mp3-плеер")

    # --- воспроизведение ---------------------------------------------------
    def play(self, kind):
        try:
            if self.backend == "mci":
                self._send(f"play luckycalc_{kind} from 0", None, 0, None)
            elif self.backend == "pygame":
                self._sounds[kind].play()
            elif self.backend in ("afplay", "player"):
                import subprocess
                subprocess.Popen(self._cmd + [self.paths[kind]],
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception as exc:
            print("Ошибка воспроизведения:", exc)


# ----------------------------------------------------------------------------
# Коната: комментарии с фактами (ИИ через API или встроенные заготовки)
# ----------------------------------------------------------------------------
AI_MODEL = "claude-haiku-5-5"
AI_URL = "https://api.anthropic.com/v1/messages"

KONATA_SYSTEM = (
    "Ты - Коната Идзуми из аниме Lucky Star: ленивая, ироничная девушка-геймер и отаку, "
    "любишь шутить и ничего не принимаешь всерьёз, но в математике соображаешь. "
    "Ты живёшь внутри калькулятора и комментируешь то, что посчитал пользователь. "
    "Расскажи ОДИН интересный и ТОЧНЫЙ факт о числе, формуле или функции из примера. "
    "Если не уверена в факте - лучше пошути, но не выдумывай. "
    "Говори по-русски, от первого лица, в женском роде, живо и коротко: "
    "максимум 2 предложения, до 200 символов. Без markdown, без списков, "
    "без кавычек вокруг реплики, только сама реплика."
)


def load_api_key():
    """Ключ берётся из переменной ANTHROPIC_API_KEY или из файла api_key.txt."""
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
    req = urllib.request.Request(AI_URL, data=body, headers={
        "content-type": "application/json",
        "x-api-key": key,
        "anthropic-version": "2023-06-01",
    })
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
    text = "".join(b.get("text", "") for b in data.get("content", [])
                   if b.get("type") == "text").strip()
    return text[:300]


def _is_prime(n):
    if n < 2:
        return False
    if n < 4:
        return True
    if n % 2 == 0 or n % 3 == 0:
        return False
    i = 5
    while i * i <= n:
        if n % i == 0 or n % (i + 2) == 0:
            return False
        i += 6
    return True


def _int_root(n, k):
    r = round(n ** (1.0 / k))
    for c in (r - 1, r, r + 1):
        if c >= 0 and c ** k == n:
            return c
    return None


_FIBS = set()
_a, _b = 0, 1
while _a < 10 ** 15:
    _FIBS.add(_a)
    _a, _b = _b, _a + _b
_FACT_OF = {math.factorial(k): k for k in range(3, 21)}
_PERFECT = {6, 28, 496, 8128, 33550336}

_SPECIAL = {
    0: "Ноль - единственное число, на которое нельзя делить. Зато на нём можно спокойно лежать, как я в выходной.",
    1: "Единица не считается ни простой, ни составной. Скромняга, но без неё не работало бы никакое умножение.",
    42: "42 - «ответ на главный вопрос жизни, вселенной и всего такого» из «Автостопом по галактике». Осталось найти вопрос.",
    100: "Слово «процент» - от латинского per centum, «на сотню».",
    365: "365 дней в обычном году, а високосный добавляет ещё один. Для меня - лишний день на игры.",
    404: "404 - «страница не найдена». Классика интернета.",
    1024: "1024 = 2¹⁰. Поэтому в «килобайте» исторически не 1000, а 1024 байта.",
    1337: "1337 - это «leet», «элита» в хакерско-геймерском сленге: цифры вместо букв.",
    2048: "2048 = 2¹¹. Как та самая игра-головоломка: я в неё могу залипнуть на весь вечер.",
}

_CONSTS = [
    (math.pi, "π ≈ 3,14159 - отношение длины окружности к диаметру. Цифры не повторяются и не кончаются, а люди запоминали десятки тысяч знаков."),
    (math.e, "e ≈ 2,71828 - число Эйлера, основание натурального логарифма. Встречается везде, где что-то растёт или затухает пропорционально самому себе."),
    ((1 + 5 ** 0.5) / 2, "1,618… - золотое сечение. Отношения соседних чисел Фибоначчи (8/5, 13/8, …) стремятся именно к нему."),
    (math.sqrt(2), "√2 ≈ 1,41421 - диагональ квадрата со стороной 1. Это число иррациональное: дробью его не записать."),
    (math.tau, "2π = τ - полный оборот в радианах. Некоторые математики считают τ удобнее, чем π."),
]

_GENERIC = [
    "Знак «=» придумал валлиец Роберт Рекорд в 1557 году: решил, что нет двух вещей более равных, чем две параллельные линии.",
    "Слово «алгебра» - от трактата аль-Хорезми, а от его имени произошло слово «алгоритм».",
    "Знак деления «÷» называется обелюс. Раньше им в рукописях помечали сомнительные места.",
    "Слово «калькулятор» идёт от латинского calculus - «камешек». Камешками когда-то и считали.",
    "Совершенное число 6 равно сумме своих делителей: 1 + 2 + 3. Следующее такое - 28.",
    "Простых чисел бесконечно много - это ещё Евклид доказал, больше двух тысяч лет назад.",
    "0,999… равно 1 - не «почти», а в точности. Математика иногда любит троллить.",
    "Ноль как полноценное число оформили в Индии, а в Европу он добрался через арабских учёных.",
]


def _parse(result):
    r = result.replace("−", "-").strip()
    try:
        return int(r)
    except ValueError:
        pass
    try:
        return float(r)
    except ValueError:
        return None


def konata_error(exc):
    if isinstance(exc, ZeroDivisionError):
        return ("Деление на ноль! Даже в играх за такое баг-репорт пишут. "
                "Результат не определён: нет числа, которое при умножении на 0 даёт 1.")
    return ("Хм, я не поняла, что тут написано. Проверь скобки и названия функций - "
            "и пересчитаем. Я бы сама проверила, но лень :3")


def konata_offline(expr, result, deg=True):
    """Подбирает факт по выражению и результату (без интернета)."""
    e = expr.replace(" ", "")
    v = _parse(result)
    c = []

    if "0.1+0.2" in e:
        c.append("В компьютере 0.1 + 0.2 на самом деле 0.30000000000000004: двоичные дроби не умеют точно хранить 0.1. Калькулятор округляет за нас.")
    if "1/3" in e or "1÷3" in e:
        c.append("1/3 = 0,333… - периодическая дробь. В двоичной системе компьютера она тоже не записывается точно.")
    if "0.999" in e:
        c.append("0,999… равно 1 - не «почти», а в точности.")

    if "fact(52)" in e:
        c.append("52! - число способов перетасовать колоду из 52 карт, около 8·10⁶⁷. Скорее всего, такой порядок карт ещё никогда не встречался.")

    if v is not None:
        for const, text in _CONSTS:
            if abs(v - const) < 1e-8 or abs(abs(v) - const) < 1e-8:
                c.append(text)
        if isinstance(v, int):
            n = abs(v)
            if v in _SPECIAL:
                c.append(_SPECIAL[v])
            if "fact(" in e and v in _FACT_OF:
                k = _FACT_OF[v]
                c.append(f"{k}! = {v} - столько способов выстроить {k} разных предметов в ряд.")
            if v in _PERFECT:
                c.append(f"{v} - совершенное число: оно равно сумме своих собственных делителей. Таких чисел очень мало.")
            if _is_prime(v) and v < 10 ** 12:
                c.append(f"{v} - простое число: делится только на 1 и на себя. А простых чисел бесконечно много, это доказал Евклид.")
            if n >= 4 and v > 0:
                r2 = _int_root(n, 2)
                if r2:
                    c.append(f"{v} = {r2}² - квадратное число: столько камешков можно выложить в квадрат {r2}×{r2}.")
                r3 = _int_root(n, 3)
                if r3 and n >= 8:
                    c.append(f"{v} = {r3}³ - столько единичных кубиков в кубе {r3}×{r3}×{r3}.")
                if n & (n - 1) == 0:
                    c.append(f"{v} = 2^{n.bit_length() - 1} - степени двойки живут во всём компьютерном: биты, память, адреса.")
                if n in _FIBS and n >= 5:
                    c.append(f"{v} - число Фибоначчи: каждое равно сумме двух предыдущих, а их отношения стремятся к золотому сечению ≈ 1,618.")
            s = str(n)
            if len(s) >= 3 and s == s[::-1]:
                c.append(f"{v} читается одинаково в обе стороны - палиндром!")
            if len(s) > 15:
                c.append(f"В этом числе {len(s)} цифр. Python считает такие точно, а вот мой интерес к ним кончился на пятой.")
        if v < 0:
            c.append("Отрицательные числа долго считали абсурдными; правила действий с ними описал индийский математик Брахмагупта ещё в VII веке.")

    if re.search(r"[+−-] [\d.]+i$", result):
        c.append("Это комплексное число: i - мнимая единица, i² = −1. Без таких чисел не обойтись в электротехнике и квантовой физике.")

    # по тому, что использовано в выражении
    if re.search(r"\b(a?sin|a?cos|a?tan)\(", e):
        if deg:
            c.append("Синус, косинус и тангенс - отношения сторон прямоугольного треугольника. Сейчас стоят градусы; в радианах полный круг - 2π.")
        else:
            c.append("Сейчас режим радиан: полный круг - 2π, а 180° - это π. Радианы нужны, чтобы формулы математического анализа выглядели красиво.")
    if re.search(r"\ba(sin|cos|tan)\(", e):
        c.append("Арксинус, арккосинус и арктангенс - обратные функции: по числу они возвращают угол.")
    if "ln(" in e:
        c.append("ln - логарифм по основанию e ≈ 2,718. На нём держатся формулы роста и распада, от вкладов до радиоактивности.")
    if re.search(r"\blog\(", e):
        c.append("log - логарифм: показывает, в какую степень нужно возвести основание. Шкала Рихтера логарифмическая: +1 балл - примерно в 32 раза больше энергии.")
    if "√" in e or "sqrt(" in e:
        c.append("По легенде, открытие того, что √2 нельзя записать дробью, сильно взбудоражило древнегреческих пифагорейцев.")
    if "^" in e or "**" in e:
        c.append("Степень - это повторное умножение, а любое число (кроме нуля) в нулевой степени равно 1. Выглядит как баг, но так надо.")
    if "/100" in e:
        c.append("Процент - это «на сотню». 1% - просто одна сотая.")
    elif "%" in e:
        c.append("Остаток от деления - основа часов: 15:00 - это 3 по модулю 12.")
    if re.search(r"\b(mean|median|stdev|variance|mode)\(", e):
        c.append("Среднее арифметическое чувствительно к выбросам, а медиана - почти нет. Поэтому «средняя зарплата» часто обманывает.")
    if "diff(" in e:
        c.append("Производная - это скорость изменения функции. Её независимо друг от друга придумали Ньютон и Лейбниц.")
    if "integrate(" in e:
        c.append("Интеграл - это площадь под кривой, а основная теорема анализа связывает его с производной.")
    if "solve(" in e:
        c.append("Квадратные уравнения умели решать ещё вавилоняне - больше четырёх тысяч лет назад.")
    if "abs(" in e:
        c.append("Модуль - расстояние от числа до нуля на числовой прямой, поэтому он никогда не отрицателен.")
    if "/" in e or "÷" in e:
        c.append("Деление - обратное умножению, поэтому на ноль делить нельзя: нет числа, которое при умножении на 0 даёт что-то кроме 0.")

    if not c:
        c.append(random.choice(_GENERIC))
    text = random.choice(c)
    if random.random() < 0.3:
        text += " :3"
    return text


# ----------------------------------------------------------------------------
# Тема «Lucky Star»: цвета и шрифт
# ----------------------------------------------------------------------------
BG = "#bfdcff"          # небо
CREAM = "#fff4df"       # кожа / дисплей
PINK = "#e8607a"        # форма
DARK = "#1f3a8a"        # волосы (тёмно-синий)
SOFT = "#5a78c8"


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


# категория: (цвет тонировки, сила, цвет рамки, цвет «толщины» снизу, обводка текста)
CATEGORIES = {
    "num": ((255, 255, 255), 0.10, (40, 80, 170), (90, 130, 200), (25, 45, 120)),
    "fn":  ((50, 110, 255), 0.40, (30, 60, 170), (70, 100, 190), (20, 40, 120)),
    "op":  ((255, 110, 140), 0.40, (170, 40, 70), (190, 90, 120), (120, 20, 50)),
    "clr": ((255, 60, 60), 0.45, (150, 20, 30), (170, 70, 80), (110, 15, 25)),
    "eq":  ((255, 255, 255), 0.0, (225, 150, 30), (200, 120, 60), (140, 40, 70)),
}
OPS = {"+", "−", "×", "÷", "x^y", "x²", "%", "mod"}
FUNCS = {"sin", "cos", "tan", "asin", "acos", "atan", "ln", "log",
         "√", "n!", "|x|", "π", "e", "Deg", "Rad"}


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


def find_custom_font():
    import glob
    for folder in (os.path.join(BASE_DIR, "assets"), BASE_DIR):
        for pattern in ("font.ttf", "font.otf", "fonts/*.ttf", "*.ttf", "*.otf"):
            hits = sorted(glob.glob(os.path.join(folder, pattern)))
            if hits:
                return hits[0]
    return None


CUSTOM_FONT = find_custom_font()
CUSTOM_FAMILY = None


def register_font():
    """Делает шрифт из assets доступным и для окна tkinter (Windows)."""
    global CUSTOM_FAMILY
    if not CUSTOM_FONT or Image is None:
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


def pick_tk_family(root):
    try:
        import tkinter.font as tkfont
        fams = set(tkfont.families(root))
    except Exception:
        return "Arial"
    if CUSTOM_FAMILY and CUSTOM_FAMILY in fams:
        return CUSTOM_FAMILY
    for f in ("Comic Relief", "Comic Sans MS", "Arial Rounded MT Bold",
              "Comfortaa", "Nunito", "Segoe UI", "Verdana", "Arial"):
        if f in fams:
            return f
    return "Arial"


_FALLBACK_FONTS = [
    "comicbd.ttf", "ARLRDBD.TTF", "segoeuib.ttf", "arialbd.ttf",
    "/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf",
    "/System/Library/Fonts/Supplemental/Comic Sans MS Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "DejaVuSans-Bold.ttf",
]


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


# ----------------------------------------------------------------------------
# Рисование: картинки-текстуры, кнопки, шапка
# ----------------------------------------------------------------------------
SS = 3  # суперсэмплинг для гладких скруглений


def load_cropped(filename):
    """Открывает картинку и вырезает нужную область (лицо)."""
    path = find_asset(filename)
    if path is None:
        return None
    img = Image.open(path).convert("RGB")
    w, h = img.size
    l, t, r, b = CROP_BOXES.get(filename, (0, 0, 1, 1))
    return img.crop((int(l * w), int(t * h), int(r * w), int(b * h)))


def cover(img, size):
    """Масштабирует картинку так, чтобы она полностью закрыла размер."""
    tw, th = size
    iw, ih = img.size
    k = max(tw / iw, th / ih)
    nw, nh = int(iw * k) + 1, int(ih * k) + 1
    img = img.resize((nw, nh), Image.LANCZOS)
    left, top = (nw - tw) // 2, (nh - th) // 2
    return img.crop((left, top, left + tw, top + th))


def rounded_mask(size, radius):
    big = Image.new("L", (size[0] * SS, size[1] * SS), 0)
    ImageDraw.Draw(big).rounded_rectangle(
        [0, 0, size[0] * SS - 1, size[1] * SS - 1], radius * SS, fill=255)
    return big.resize(size, Image.LANCZOS)


def rounded_layer(canvas_size, box, radius, fill=None, outline=None, width=0):
    """Прозрачный слой со скруглённым прямоугольником (гладкий)."""
    big = Image.new("RGBA", (canvas_size[0] * SS, canvas_size[1] * SS), (0, 0, 0, 0))
    x0, y0, x1, y1 = [v * SS for v in box]
    ImageDraw.Draw(big).rounded_rectangle(
        [x0, y0, x1 - 1, y1 - 1], radius * SS,
        fill=fill, outline=outline, width=width * SS)
    return big.resize(canvas_size, Image.LANCZOS)


def draw_star(d, cx, cy, r, fill, outline=None):
    pts = []
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5
        rad = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    d.polygon(pts, fill=fill, outline=outline)


def render_button(base, label, size, state="normal", cat="num"):
    tint, alpha, edge, shadow, stroke = CATEGORIES[cat]
    W, H = size
    depth = 5
    r = 14
    top = {"normal": 0, "hover": 0, "pressed": depth - 2}[state]
    body_box = (2, 2 + top, W - 2, H - depth + top)
    bw, bh = body_box[2] - body_box[0], body_box[3] - body_box[1]

    canvas = Image.new("RGBA", size, hex_rgb(BG) + (255,))
    # «толщина» кнопки снизу
    canvas = Image.alpha_composite(canvas, rounded_layer(
        size, (2, 2 + depth, W - 2, H - 1 if top == 0 else H - 1 - 2),
        r, fill=shadow + (255,)))

    body = cover(base, (bw, bh))
    if alpha > 0:
        body = Image.blend(body, Image.new("RGB", body.size, tint), alpha)
    if cat == "num":
        body = Image.blend(body, Image.new("RGB", body.size, (255, 255, 255)), 0.10)
    if state == "hover":
        body = ImageEnhance.Brightness(body).enhance(1.12)
    elif state == "pressed":
        body = ImageEnhance.Brightness(body).enhance(0.78)
    canvas.paste(body.convert("RGBA"), (body_box[0], body_box[1]), rounded_mask((bw, bh), r))

    # блик сверху
    canvas = Image.alpha_composite(canvas, rounded_layer(
        size, (body_box[0] + 5, body_box[1] + 3, body_box[2] - 5, body_box[1] + 9),
        3, fill=(255, 255, 255, 70)))
    # рамка
    canvas = Image.alpha_composite(canvas, rounded_layer(
        size, body_box, r, outline=edge + (255,), width=2))

    # подпись
    img = canvas.convert("RGB")
    draw = ImageDraw.Draw(img)
    fs = 48 if (len(label) == 1 and not label.isalnum()) else 34
    font = get_font(fs)
    sw = 3
    while fs > 12:
        bbox = draw.textbbox((0, 0), label, font=font, stroke_width=sw)
        if bbox[2] - bbox[0] <= bw - 14:
            break
        fs -= 2
        font = get_font(fs)
    bbox = draw.textbbox((0, 0), label, font=font, stroke_width=sw)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    x = body_box[0] + (bw - tw) // 2 - bbox[0]
    y = body_box[1] + (bh - th) // 2 - bbox[1]
    draw.text((x, y), label, font=font, fill="white",
              stroke_width=sw, stroke_fill=stroke)
    return img


def render_title(text, size=(330, 76)):
    """Логотип в стиле аниме: розовые буквы, белая и синяя обводка, звёздочки."""
    layer = Image.new("RGBA", (size[0] * SS, size[1] * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    fs = 54 * SS
    font = get_font(fs)
    while fs > 20 * SS:
        bbox = d.textbbox((0, 0), text, font=font, stroke_width=8 * SS)
        if bbox[2] - bbox[0] <= (size[0] - 50) * SS:
            break
        fs -= 2 * SS
        font = get_font(fs)
    bbox = d.textbbox((0, 0), text, font=font, stroke_width=8 * SS)
    x = (size[0] * SS - (bbox[2] - bbox[0])) // 2 - bbox[0]
    y = (size[1] * SS - (bbox[3] - bbox[1])) // 2 - bbox[1]
    d.text((x, y), text, font=font, fill=hex_rgb(DARK), stroke_width=8 * SS,
           stroke_fill=hex_rgb(DARK))
    d.text((x, y), text, font=font, fill="white", stroke_width=5 * SS, stroke_fill="white")
    d.text((x, y), text, font=font, fill=hex_rgb(PINK))
    for cx, cy, rr, col in ((14, 18, 9, (255, 214, 64)), (size[0] - 14, 20, 7, (255, 214, 64)),
                            (size[0] - 20, size[1] - 14, 10, (255, 150, 180)),
                            (22, size[1] - 12, 6, (255, 150, 180))):
        draw_star(d, cx * SS, cy * SS, rr * SS, col, outline=hex_rgb(DARK))
    layer = layer.resize(size, Image.LANCZOS)
    out = Image.new("RGB", size, hex_rgb(BG))
    out.paste(layer, mask=layer.split()[3])
    return out


def render_avatar(base, d=70, bg=BG):
    """Круглая аватарка с белым кольцом и тёмной окантовкой."""
    n = d + 8
    out = Image.new("RGBA", (n, n), hex_rgb(bg) + (255,))
    out = Image.alpha_composite(out, rounded_layer(
        (n, n), (0, 0, n, n), n // 2, fill=hex_rgb(DARK) + (255,)))
    out = Image.alpha_composite(out, rounded_layer(
        (n, n), (2, 2, n - 2, n - 2), (n - 4) // 2, fill=(255, 255, 255, 255)))
    inner = d - 4
    face = cover(base, (inner, inner)).convert("RGBA")
    out.paste(face, (6, 6), rounded_mask((inner, inner), inner // 2))
    return out.convert("RGB")


def render_music_icon(on, d=46):
    """Круглая кнопка с нотой; в выключенном состоянии - серая и зачёркнутая."""
    s = SS
    big = d * s
    img = Image.new("RGBA", (big, big), hex_rgb(BG) + (255,))
    dr = ImageDraw.Draw(img)
    fill = hex_rgb(PINK) if on else (150, 160, 185)
    dr.ellipse([2 * s, 2 * s, big - 2 * s, big - 2 * s], fill=fill,
               outline=hex_rgb(DARK), width=3 * s)
    cx, cy = big / 2, big / 2
    dr.ellipse([cx - 11 * s, cy + 2 * s, cx + 1 * s, cy + 11 * s], fill="white")
    dr.rectangle([cx - 2 * s, cy - 12 * s, cx + 1 * s, cy + 7 * s], fill="white")
    dr.polygon([(cx + 1 * s, cy - 12 * s), (cx + 10 * s, cy - 6 * s),
                (cx + 1 * s, cy - 3 * s)], fill="white")
    if not on:
        dr.line([(9 * s, big - 9 * s), (big - 9 * s, 9 * s)],
                fill=hex_rgb(DARK), width=5 * s)
    return img.resize((d, d), Image.LANCZOS).convert("RGB")


# ----------------------------------------------------------------------------
# Раскладка кнопок: (подпись, действие, аргумент[, колонок])
# ----------------------------------------------------------------------------
LAYOUT = [
    [("Deg", "mode", None), ("sin", "ins", "sin("), ("cos", "ins", "cos("),
     ("tan", "ins", "tan("), ("ln", "ins", "ln("), ("log", "ins", "log(")],
    [("asin", "ins", "asin("), ("acos", "ins", "acos("), ("atan", "ins", "atan("),
     ("√", "ins", "√("), ("x²", "ins", "^2"), ("x^y", "ins", "^")],
    [("π", "ins", "π"), ("e", "ins", "e"), ("n!", "ins", "fact("),
     ("|x|", "ins", "abs("), ("(", "ins", "("), (")", "ins", ")")],
    [("7", "ins", "7"), ("8", "ins", "8"), ("9", "ins", "9"),
     ("÷", "ins", "÷"), ("C", "clear", None), ("DEL", "back", None)],
    [("4", "ins", "4"), ("5", "ins", "5"), ("6", "ins", "6"),
     ("×", "ins", "×"), ("%", "ins", "/100"), ("mod", "ins", "%")],
    [("1", "ins", "1"), ("2", "ins", "2"), ("3", "ins", "3"),
     ("−", "ins", "−"), ("Ans", "ans", None), (",", "ins", ",")],
    [("0", "ins", "0"), (".", "ins", "."), ("x", "ins", "x"),
     ("+", "ins", "+"), ("=", "eq", None, 2)],
]

BTN_W, BTN_H = 92, 70


class ImgButton:
    """Кнопка-картинка: обычная / при наведении / нажатая."""

    def __init__(self, app, row, col, span, label, action, arg):
        self.app, self.action, self.arg = app, action, arg
        self.span = span
        self.cat = category(label, action)
        self.sound = "exact" if action == "eq" else "basic"
        self.base = app.base_exact if action == "eq" else app.base_basic
        self.images = self.make(label)
        self.widget = tk.Label(app.root, image=self.images["normal"], bd=0,
                               cursor="hand2", bg=BG)
        self.widget.grid(row=row, column=col, columnspan=span, padx=2, pady=1)
        self.widget.bind("<ButtonPress-1>", self.on_press)
        self.widget.bind("<ButtonRelease-1>",
                         lambda e: self.widget.configure(image=self.images["hover"]))
        self.widget.bind("<Enter>",
                         lambda e: self.widget.configure(image=self.images["hover"]))
        self.widget.bind("<Leave>",
                         lambda e: self.widget.configure(image=self.images["normal"]))

    def make(self, label):
        size = (BTN_W * self.span + 4 * (self.span - 1), BTN_H)
        imgs = {}
        for st in ("normal", "hover", "pressed"):
            imgs[st] = ImageTk.PhotoImage(
                render_button(self.base, label, size, st, self.cat))
        return imgs

    def set_label(self, label):
        self.images = self.make(label)
        self.widget.configure(image=self.images["normal"])

    def on_press(self, _event):
        self.widget.configure(image=self.images["pressed"])
        self.app.press(self.action, self.arg, self.sound, self)


class CalculatorApp:
    def __init__(self, root):
        self.root = root
        root.title("Lucky Calc ☆ профмат калькулятор")
        root.configure(bg=BG)
        root.resizable(False, False)

        register_font()
        self.family = pick_tk_family(root)
        self.sounds = Sounds()
        self.music = BackgroundMusic(volume=0.35) if BackgroundMusic else None
        if self.music and self.music.backend:
            self.music.start()
            root.after(200, self.music_tick)
        root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.last_answer = "0"
        self.refs = []
        self.mode_button = None

        self.base_basic = load_cropped("basicButton.jpg")
        self.base_exact = load_cropped("exactButton.jpg")
        if self.base_basic is None:
            self.base_basic = Image.new("RGB", (200, 200), (60, 90, 200))
        if self.base_exact is None:
            self.base_exact = self.base_basic

        self.api_key = load_api_key()
        self.token = 0
        self.q = queue.Queue()
        self._type_job = None

        self.build_header()
        self.build_display()
        self.build_konata()
        self.build_buttons()
        self.root.after(150, self.poll)
        self.greet()

    # ---- шапка --------------------------------------------------------------
    def build_header(self):
        avatar = ImageTk.PhotoImage(render_avatar(self.base_exact, 62))
        title = ImageTk.PhotoImage(render_title("Lucky Calc"))
        self.refs += [avatar, title]
        try:
            self.root.iconphoto(True, avatar)
        except Exception:
            pass
        head = tk.Frame(self.root, bg=BG)
        head.grid(row=0, column=0, columnspan=6, pady=(10, 2))
        tk.Label(head, image=avatar, bg=BG, bd=0).pack(side="left", padx=(0, 10))
        tk.Label(head, image=title, bg=BG, bd=0).pack(side="left")
        if self.music and self.music.backend:
            self.music_imgs = {
                True: ImageTk.PhotoImage(render_music_icon(True)),
                False: ImageTk.PhotoImage(render_music_icon(False)),
            }
            self.music_btn = tk.Label(head, image=self.music_imgs[self.music.playing],
                                      bg=BG, bd=0, cursor="hand2")
            self.music_btn.pack(side="left", padx=(8, 0))
            self.music_btn.bind("<Button-1>", lambda e: self.toggle_music())

    # ---- дисплей ----------------------------------------------------------
    def build_display(self):
        card = tk.Frame(self.root, bg=CREAM, highlightbackground=PINK,
                        highlightcolor=PINK, highlightthickness=4)
        card.grid(row=1, column=0, columnspan=6, sticky="ew", padx=10, pady=(4, 8))
        self.history = tk.StringVar(value=" ")
        tk.Label(card, textvariable=self.history, anchor="e", bg=CREAM, fg=SOFT,
                 font=(self.family, 12, "bold")).pack(fill="x", padx=10, pady=(6, 0))
        self.entry = tk.Entry(card, font=(self.family, 26, "bold"), justify="right",
                              bg=CREAM, fg=DARK, relief="flat", bd=0,
                              insertbackground=PINK, highlightthickness=0)
        self.entry.pack(fill="x", padx=10, pady=(0, 8), ipady=4)
        self.entry.focus_set()
        self.entry.bind("<Return>", lambda e: (self.press("eq", None, "exact", None), "break")[1])
        self.entry.bind("<KP_Enter>", lambda e: (self.press("eq", None, "exact", None), "break")[1])
        self.entry.bind("<Escape>", lambda e: self.press("clear", None, "basic", None))
        self.entry.bind("<Key>", self.on_key)

    # ---- кнопки -----------------------------------------------------------
    def build_buttons(self):
        for r, row in enumerate(LAYOUT):
            c = 0
            for spec in row:
                label, action, arg = spec[:3]
                span = spec[3] if len(spec) > 3 else 1
                btn = ImgButton(self, r + 3, c, span, label, action, arg)
                if action == "mode":
                    self.mode_button = btn
                c += span

    # ---- музыка -----------------------------------------------------------
    def toggle_music(self):
        on = self.music.toggle()
        self.music_btn.configure(image=self.music_imgs[on])

    def music_tick(self):
        """Следит за лупом музыки (в главном потоке, как нужно Windows MCI)."""
        if self.music:
            self.music.poll()
        self.root.after(200, self.music_tick)

    def on_close(self):
        if self.music:
            self.music.stop()
        self.root.destroy()

    # ---- Коната ----------------------------------------------------------
    def build_konata(self):
        white = "#ffffff"
        self.k_img = {
            "idle": ImageTk.PhotoImage(render_avatar(self.base_exact, 64, white)),
            "talk": ImageTk.PhotoImage(render_avatar(self.base_basic, 64, white)),
        }
        card = tk.Frame(self.root, bg=white, highlightbackground=DARK,
                        highlightcolor=DARK, highlightthickness=3)
        card.grid(row=2, column=0, columnspan=6, sticky="ew", padx=10, pady=(0, 8))
        self.k_avatar = tk.Label(card, image=self.k_img["idle"], bg=white,
                                 bd=0, cursor="hand2")
        self.k_avatar.pack(side="left", padx=(8, 6), pady=6, anchor="n")
        self.k_avatar.bind("<Button-1>", lambda e: self.random_fact())
        right = tk.Frame(card, bg=white)
        right.pack(side="left", fill="both", expand=True, padx=(0, 8), pady=4)
        tk.Label(right, text="Коната", fg=PINK, bg=white, anchor="w",
                 font=(self.family, 11, "bold")).pack(fill="x")
        self.k_text = tk.Label(right, text="", bg=white, fg=DARK, justify="left",
                               anchor="nw", wraplength=430, height=4,
                               font=(self.family, 11))
        self.k_text.pack(fill="x")

    def greet(self):
        hello = "Привет, я Коната! Считай что-нибудь - расскажу факт. Нажми на мою аватарку, если хочешь случайный."
        if not self.api_key:
            hello += " (Ключа ИИ нет, так что я болтаю по своим заготовкам.)"
        self.say(hello)

    def say(self, text):
        if self._type_job is not None:
            self.root.after_cancel(self._type_job)
            self._type_job = None
        self._type_text = text
        self._type_i = 0
        self.k_avatar.configure(image=self.k_img["talk"])
        self._type_step()

    def _type_step(self):
        self._type_i += 2
        self.k_text.configure(text=self._type_text[:self._type_i])
        if self._type_i < len(self._type_text):
            self._type_job = self.root.after(18, self._type_step)
        else:
            self._type_job = None
            self.k_avatar.configure(image=self.k_img["idle"])

    def poll(self):
        """Забирает ответы ИИ из фонового потока (tkinter трогаем только отсюда)."""
        try:
            while True:
                token, text = self.q.get_nowait()
                if token == self.token:
                    self.say(text)
        except queue.Empty:
            pass
        self.root.after(150, self.poll)

    def ask_ai(self, prompt, fallback):
        self.token += 1
        token = self.token
        if not self.api_key:
            self.say(fallback)
            return
        self.say("Хм, дай-ка подумать…")

        def worker():
            try:
                text = call_claude(self.api_key, prompt)
            except Exception as exc:
                print("ИИ Конаты недоступен, использую заготовки:", exc)
                note = str(exc).replace("\n", " ")[:55]
                text = f"{fallback} [ИИ: {note}]"
            self.q.put((token, text or fallback))

        threading.Thread(target=worker, daemon=True).start()

    def comment(self, expr, result):
        angles = "градусы" if State.degrees else "радианы"
        prompt = f"Выражение: {expr}\nРезультат: {result}\nУглы: {angles}"
        self.ask_ai(prompt, konata_offline(expr, result, State.degrees))

    def random_fact(self):
        self.ask_ai("Расскажи случайный интересный факт о числах или математике.",
                    random.choice(_GENERIC))

    def on_key(self, event):
        if event.keysym not in ("Return", "KP_Enter") and event.char:
            self.sounds.play("basic")

    # ---- логика -----------------------------------------------------------
    def press(self, action, arg, kind, button):
        self.sounds.play(kind)
        e = self.entry
        if action == "ins":
            if e.get().startswith("Ошибка"):
                e.delete(0, "end")
            e.insert("insert", arg)
        elif action == "clear":
            e.delete(0, "end")
            self.history.set(" ")
        elif action == "back":
            pos = e.index("insert")
            if pos > 0:
                e.delete(pos - 1)
        elif action == "ans":
            e.insert("insert", self.last_answer)
        elif action == "mode":
            State.degrees = not State.degrees
            if self.mode_button:
                self.mode_button.set_label("Deg" if State.degrees else "Rad")
        elif action == "eq":
            self.equals()
        e.focus_set()

    def equals(self):
        expr = self.entry.get().strip()
        if not expr:
            return
        self.history.set(expr + " =")
        try:
            result = calculate(expr)
        except ZeroDivisionError as exc:
            self.show("Ошибка: деление на ноль")
            self.token += 1
            self.say(konata_error(exc))
            return
        except Exception as exc:
            self.show(f"Ошибка: {exc}")
            self.token += 1
            self.say(konata_error(exc))
            return
        self.last_answer = result
        self.show(result)
        self.comment(expr, result)

    def show(self, text):
        self.entry.delete(0, "end")
        self.entry.insert(0, text)


def main():
    if tk is None or Image is None or ImageTk is None:
        sys.exit("Нужны tkinter и Pillow:  pip install pillow  "
                 "(tkinter входит в стандартный Python; на Linux: sudo apt install python3-tk)")
    root = tk.Tk()
    CalculatorApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
