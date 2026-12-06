"""Виджеты интерфейса."""

try:
  import tkinter as tk
except ImportError:
  tk = None

try:
  from PIL import ImageTk
except ImportError:
  ImageTk = None

from .renderer import render_button
from .theme import BG, BTN_H, BTN_W, category


class ImgButton:

  def __init__(self, app, row, col, span, label, action, arg):
    self.app, self.action, self.arg = app, action, arg
    self.span = span
    self.label = label
    self.cat = category(label, action)
    self.sound = "exact" if action == "eq" else "basic"
    self.base_tag = "exact" if action == "eq" else "basic"
    self.base = app.base_exact if action == "eq" else app.base_basic
    self.size = (BTN_W * self.span + 4 * (self.span - 1), BTN_H)
    self.images = {"normal": self._render_state("normal")}
    self.widget = tk.Label(
        app.root, image=self.images["normal"], bd=0, cursor="hand2", bg=BG
    )
    self.widget.grid(row=row, column=col, columnspan=span, padx=2, pady=1)
    self.widget.bind("<ButtonPress-1>", self.on_press)
    self.widget.bind(
        "<ButtonRelease-1>",
        lambda e: self.widget.configure(image=self._image("hover")),
    )
    self.widget.bind(
        "<Enter>", lambda e: self.widget.configure(image=self._image("hover"))
    )
    self.widget.bind(
        "<Leave>", lambda e: self.widget.configure(image=self._image("normal"))
    )

  def _render_state(self, state):
    return ImageTk.PhotoImage(
        render_button(
            self.base, self.label, self.size, state, self.cat, self.base_tag
        )
    )

  def _image(self, state):
    img = self.images.get(state)
    if img is None:
      img = self._render_state(state)
      self.images[state] = img
    return img

  def set_label(self, label):
    self.label = label
    self.images = {"normal": self._render_state("normal")}
    self.widget.configure(image=self.images["normal"])

  def on_press(self, _event):
    self.widget.configure(image=self._image("pressed"))
    self.app.press(self.action, self.arg, self.sound, self)
