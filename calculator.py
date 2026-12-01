#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import ast
import cmath
from decimal import Decimal  # noqa: F401
from fractions import Fraction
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


def resource_path(relative_path: str) -> str:
  base_path = getattr(
      sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__))
  )
  return os.path.join(base_path, relative_path)


try:
  import tkinter as tk
except ImportError:
  tk = None

try:
  from PIL import Image, ImageDraw, ImageEnhance, ImageFont
except ImportError:
  Image = None

try:
  from PIL import ImageTk
except ImportError:
  ImageTk = None

try:
  import sympy as sp
except ImportError:
  sp = None

try:
  from music import BackgroundMusic
except Exception:
  BackgroundMusic = None

BASE_DIR = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
SS = 3


def find_asset(name):
  for folder in (os.path.join(BASE_DIR, "assets"), BASE_DIR):
    path = os.path.join(folder, name)
    if os.path.exists(path):
      return path
  return None
