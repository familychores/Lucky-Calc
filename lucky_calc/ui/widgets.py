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
    self.cat = category(label, action)
    self.sound = "exact" if action == "eq" else "basic"
    self.base = app.base_exact if action == "eq" else app.base_basic
    self.images = self.make(label)
    self.widget = tk.Label(
        app.root, image=self.images["normal"], bd=0, cursor="hand2", bg=BG
    )
    self.widget.grid(row=row, column=col, columnspan=span, padx=2, pady=1)
    self.widget.bind("<ButtonPress-1>", self.on_press)
    self.widget.bind(
        "<ButtonRelease-1>",
        lambda e: self.widget.configure(image=self.images["hover"]),
    )
    self.widget.bind(
        "<Enter>", lambda e: self.widget.configure(image=self.images["hover"])
    )
    self.widget.bind(
        "<Leave>", lambda e: self.widget.configure(image=self.images["normal"])
    )

  def make(self, label):
    size = (BTN_W * self.span + 4 * (self.span - 1), BTN_H)
    imgs = {}
    for st in ("normal", "hover", "pressed"):
      imgs[st] = ImageTk.PhotoImage(
          render_button(self.base, label, size, st, self.cat)
      )
    return imgs

  def set_label(self, label):
    self.images = self.make(label)
    self.widget.configure(image=self.images["normal"])

  def on_press(self, _event):
    self.widget.configure(image=self.images["pressed"])
    self.app.press(self.action, self.arg, self.sound, self)
