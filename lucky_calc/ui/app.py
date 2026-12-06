"""Главное окно и логика приложения Lucky Calc."""

import queue
import random
import sys
import threading

try:
  import tkinter as tk
except ImportError:
  tk = None

try:
  from PIL import Image, ImageTk
except ImportError:
  Image = None
  ImageTk = None

from lucky_calc.audio import AudioManager
from lucky_calc.engine import State, calculate
from lucky_calc.konata import (
    GENERIC_FACTS,
    call_claude,
    konata_error,
    konata_offline,
    load_api_key,
)

from .renderer import load_cropped, render_avatar, render_music_icon, render_title
from .theme import (
    BG,
    BTN_H,
    BTN_W,
    CREAM,
    DARK,
    LAYOUT,
    PINK,
    SOFT,
    compute_ui_scale,
    pick_tk_family,
    register_font,
)
from .widgets import ImgButton


class CalculatorApp:

  def __init__(self, root, enable_music=True, scale=None):
    self.root = root
    root.title("Lucky Calc ☆ профмат калькулятор")
    root.configure(bg=BG)
    root.resizable(False, False)

    register_font()
    self.family = pick_tk_family(root)
    try:
      dpi = root.winfo_fpixels("1i")
    except Exception:
      dpi = 96.0
    self.scale = compute_ui_scale(root.winfo_screenheight(), dpi, override=scale)
    self.btn_w = self._px(BTN_W)
    self.btn_h = self._px(BTN_H)
    self._enable_music = enable_music
    self.audio = None
    self.sounds = None
    self.music = None
    self._audio_job = None
    self._music_job = None
    self._poll_job = None
    self._pending_ai = 0
    self._head_frame = None
    self.music_btn = None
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
    self._audio_job = self.root.after_idle(self._init_audio)
    self.greet()

  def _px(self, value):
    return max(1, round(value * self.scale))

  def _font(self, size, *style):
    return (self.family, max(8, round(size * self.scale)), *style)

  def build_header(self):
    avatar = ImageTk.PhotoImage(render_avatar(self.base_exact, self._px(62)))
    title = ImageTk.PhotoImage(
        render_title("Lucky Calc", (self._px(330), self._px(76)))
    )
    self.refs += [avatar, title]
    try:
      self.root.iconphoto(True, avatar)
    except Exception:
      pass
    head = tk.Frame(self.root, bg=BG)
    head.grid(
        row=0, column=0, columnspan=6, pady=(self._px(10), self._px(2))
    )
    self._head_frame = head
    tk.Label(head, image=avatar, bg=BG, bd=0).pack(
        side="left", padx=(0, self._px(10))
    )
    tk.Label(head, image=title, bg=BG, bd=0).pack(side="left")

  def _init_audio(self):
    self._audio_job = None
    self.audio = AudioManager(
        music_volume=0.35, enable_music=self._enable_music
    )
    self.sounds = self.audio.sounds
    self.music = self.audio.music
    if self.audio.has_music:
      self.audio.start_music()
      if self._head_frame is not None:
        icon_d = self._px(46)
        self.music_imgs = {
            True: ImageTk.PhotoImage(render_music_icon(True, icon_d)),
            False: ImageTk.PhotoImage(render_music_icon(False, icon_d)),
        }
        self.music_btn = tk.Label(
            self._head_frame,
            image=self.music_imgs[self.audio.music_playing],
            bg=BG,
            bd=0,
            cursor="hand2",
        )
        self.music_btn.pack(side="left", padx=(self._px(8), 0))
        self.music_btn.bind("<Button-1>", lambda e: self.toggle_music())
      if self.audio.music.backend == "mci":
        self._music_job = self.root.after(200, self.music_tick)

  def build_display(self):
    card = tk.Frame(
        self.root,
        bg=CREAM,
        highlightbackground=PINK,
        highlightcolor=PINK,
        highlightthickness=max(2, self._px(4)),
    )
    card.grid(
        row=1,
        column=0,
        columnspan=6,
        sticky="ew",
        padx=self._px(10),
        pady=(self._px(4), self._px(8)),
    )
    self.history = tk.StringVar(value=" ")
    tk.Label(
        card,
        textvariable=self.history,
        anchor="e",
        bg=CREAM,
        fg=SOFT,
        font=self._font(12, "bold"),
    ).pack(fill="x", padx=self._px(10), pady=(self._px(6), 0))
    self.entry = tk.Entry(
        card,
        font=self._font(26, "bold"),
        width=1,
        justify="right",
        bg=CREAM,
        fg=DARK,
        relief="flat",
        bd=0,
        insertbackground=PINK,
        highlightthickness=0,
    )
    self.entry.pack(
        fill="x",
        padx=self._px(10),
        pady=(0, self._px(8)),
        ipady=self._px(4),
    )
    self.entry.focus_set()
    self.entry.bind(
        "<Return>", lambda e: (self.press("eq", None, "exact", None), "break")[1]
    )
    self.entry.bind(
        "<KP_Enter>",
        lambda e: (self.press("eq", None, "exact", None), "break")[1],
    )
    self.entry.bind(
        "<Escape>", lambda e: self.press("clear", None, "basic", None)
    )
    self.entry.bind("<Control-KeyPress>", self._on_ctrl_key)
    self.entry.bind("<Key>", self.on_key)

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

  def toggle_music(self):
    if not self.audio:
      return
    on = self.audio.toggle_music()
    if self.music_btn:
      self.music_btn.configure(image=self.music_imgs[on])

  def music_tick(self):
    self._music_job = None
    if self.audio:
      self.audio.poll_music()
      if self.audio.music and self.audio.music.backend == "mci":
        self._music_job = self.root.after(200, self.music_tick)

  def _cancel_job(self, attr):
    job = getattr(self, attr)
    if job is not None:
      try:
        self.root.after_cancel(job)
      except Exception:
        pass
      setattr(self, attr, None)

  def on_close(self):
    for attr in ("_audio_job", "_music_job", "_poll_job", "_type_job"):
      self._cancel_job(attr)
    if self.audio:
      self.audio.close()
    self.root.destroy()

  def build_konata(self):
    white = "#ffffff"
    k_d = self._px(64)
    self.k_img = {
        "idle": ImageTk.PhotoImage(render_avatar(self.base_exact, k_d, white)),
        "talk": ImageTk.PhotoImage(render_avatar(self.base_basic, k_d, white)),
    }
    card = tk.Frame(
        self.root,
        bg=white,
        highlightbackground=DARK,
        highlightcolor=DARK,
        highlightthickness=max(2, self._px(3)),
    )
    card.grid(
        row=2,
        column=0,
        columnspan=6,
        sticky="ew",
        padx=self._px(10),
        pady=(0, self._px(8)),
    )
    self.k_avatar = tk.Label(
        card, image=self.k_img["idle"], bg=white, bd=0, cursor="hand2"
    )
    self.k_avatar.pack(
        side="left",
        padx=(self._px(8), self._px(6)),
        pady=self._px(6),
        anchor="n",
    )
    self.k_avatar.bind("<Button-1>", lambda e: self.random_fact())
    right = tk.Frame(card, bg=white)
    right.pack(
        side="left",
        fill="both",
        expand=True,
        padx=(0, self._px(8)),
        pady=self._px(4),
    )
    tk.Label(
        right,
        text="Коната",
        fg=PINK,
        bg=white,
        anchor="w",
        font=self._font(11, "bold"),
    ).pack(fill="x")
    self.k_text = tk.Label(
        right,
        text="",
        bg=white,
        fg=DARK,
        justify="left",
        anchor="nw",
        wraplength=self._px(430),
        height=4,
        font=self._font(11),
    )
    self.k_text.pack(fill="x")

  def greet(self):
    hello = (
        "Привет, я Коната! Считай что-нибудь - расскажу факт. Нажми на мою"
        " аватарку, если хочешь случайный."
    )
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
    self.k_text.configure(text=self._type_text[: self._type_i])
    if self._type_i < len(self._type_text):
      self._type_job = self.root.after(18, self._type_step)
    else:
      self._type_job = None
      self.k_avatar.configure(image=self.k_img["idle"])

  def poll(self):
    self._poll_job = None
    try:
      while True:
        token, text = self.q.get_nowait()
        self._pending_ai = max(0, self._pending_ai - 1)
        if token == self.token:
          self.say(text)
    except queue.Empty:
      pass
    if self._pending_ai > 0:
      self._poll_job = self.root.after(100, self.poll)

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

    self._pending_ai += 1
    if self._poll_job is None:
      self._poll_job = self.root.after(100, self.poll)
    threading.Thread(target=worker, daemon=True).start()

  def comment(self, expr, result):
    angles = "градусы" if State.degrees else "радианы"
    prompt = f"Выражение: {expr}\nРезультат: {result}\nУглы: {angles}"
    try:
      fallback = konata_offline(expr, result, State.degrees)
    except Exception:
      fallback = random.choice(GENERIC_FACTS)
    self.ask_ai(prompt, fallback)

  def random_fact(self):
    self.ask_ai(
        "Расскажи случайный интересный факт о числах или математике.",
        random.choice(GENERIC_FACTS),
    )

  def _on_ctrl_key(self, event):
    ks = event.keysym
    if ks in ("a", "A", "Cyrillic_ef", "Cyrillic_EF"):
      self.entry.selection_range(0, "end")
      self.entry.icursor("end")
      return "break"
    if ks in ("Cyrillic_es", "Cyrillic_ES"):
      self.entry.event_generate("<<Copy>>")
      return "break"
    if ks in ("Cyrillic_em", "Cyrillic_EM"):
      self.entry.event_generate("<<Paste>>")
      return "break"
    if ks in ("Cyrillic_che", "Cyrillic_CHE"):
      self.entry.event_generate("<<Cut>>")
      return "break"
    return None

  def on_key(self, event):
    if event.state & 0x4 or event.state & 0x8:
      return
    if event.keysym not in ("Return", "KP_Enter") and event.char and self.audio:
      self.audio.play_sfx("basic")

  def press(self, action, arg, kind, button):
    if self.audio:
      self.audio.play_sfx(kind)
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


def run(enable_music: bool = True, scale: float | None = None):
  if tk is None or Image is None or ImageTk is None:
    sys.exit("Нужны tkinter и pillow: pip install pillow")
  register_font()
  root = tk.Tk(className="lucky-calc")
  CalculatorApp(root, enable_music=enable_music, scale=scale)
  root.mainloop()
