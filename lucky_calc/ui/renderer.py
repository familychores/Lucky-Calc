"""Рендеринг кнопок, заголовка, аватара и иконок на Pillow."""

import hashlib
import math
import os

try:
  from PIL import Image, ImageDraw, ImageEnhance
except ImportError:
  Image = None
  ImageDraw = None
  ImageEnhance = None

from lucky_calc.paths import cache_dir, find_asset

from .theme import (
    BG,
    BTN_H,
    CATEGORIES,
    CROP_BOXES,
    DARK,
    PINK,
    SS,
    get_font,
    hex_rgb,
)


def load_cropped(filename):
  path = find_asset(filename)
  if path is None:
    return None
  img = Image.open(path).convert("RGB")
  w, h = img.size
  l, t, r, b = CROP_BOXES.get(filename, (0, 0, 1, 1))
  return img.crop((int(l * w), int(t * h), int(r * w), int(b * h)))


def cover(img, size):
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
      [0, 0, size[0] * SS - 1, size[1] * SS - 1], radius * SS, fill=255
  )
  return big.resize(size, Image.LANCZOS)


def rounded_layer(canvas_size, box, radius, fill=None, outline=None, width=0):
  big = Image.new("RGBA", (canvas_size[0] * SS, canvas_size[1] * SS), (0, 0, 0, 0))
  x0, y0, x1, y1 = [v * SS for v in box]
  ImageDraw.Draw(big).rounded_rectangle(
      [x0, y0, x1 - 1, y1 - 1],
      radius * SS,
      fill=fill,
      outline=outline,
      width=width * SS,
  )
  return big.resize(canvas_size, Image.LANCZOS)


def draw_star(d, cx, cy, r, fill, outline=None):
  pts = []
  for i in range(10):
    ang = -math.pi / 2 + i * math.pi / 5
    rad = r if i % 2 == 0 else r * 0.45
    pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
  d.polygon(pts, fill=fill, outline=outline)


_BASE_CACHE = {}
_ASSET_SIG = None


def _asset_signature():
  global _ASSET_SIG
  if _ASSET_SIG is not None:
    return _ASSET_SIG
  h = hashlib.sha256(str(SS).encode("ascii"))
  for name in ("basicButton.jpg", "exactButton.jpg"):
    path = find_asset(name)
    if path:
      try:
        st = os.stat(path)
        h.update(f"{name}:{st.st_mtime_ns}:{st.st_size};".encode("utf-8"))
      except OSError:
        h.update(name.encode("utf-8"))
  _ASSET_SIG = h.hexdigest()[:12]
  return _ASSET_SIG


def _render_button_base(base, size, state="normal", cat="num"):
  tint, alpha, edge, shadow, _stroke = CATEGORIES[cat]
  W, H = size
  k = H / BTN_H
  depth = max(3, round(5 * k))
  r = max(6, round(14 * k))
  pad = max(1, round(2 * k))
  shift = max(1, round(2 * k))
  top = {"normal": 0, "hover": 0, "pressed": depth - shift}[state]
  body_box = (pad, pad + top, W - pad, H - depth + top)
  bw, bh = body_box[2] - body_box[0], body_box[3] - body_box[1]

  canvas = Image.new("RGBA", size, hex_rgb(BG) + (255,))
  canvas = Image.alpha_composite(
      canvas,
      rounded_layer(
          size,
          (pad, pad + depth, W - pad, H - 1 if top == 0 else H - 1 - shift),
          r,
          fill=shadow + (255,),
      ),
  )

  body = cover(base, (bw, bh))
  if alpha > 0:
    body = Image.blend(body, Image.new("RGB", body.size, tint), alpha)
  if cat == "num":
    body = Image.blend(
        body, Image.new("RGB", body.size, (255, 255, 255)), 0.10
    )
  if state == "hover":
    body = ImageEnhance.Brightness(body).enhance(1.12)
  elif state == "pressed":
    body = ImageEnhance.Brightness(body).enhance(0.78)
  canvas.paste(
      body.convert("RGBA"), (body_box[0], body_box[1]), rounded_mask((bw, bh), r)
  )

  gp = max(2, round(5 * k))
  gy0 = max(1, round(3 * k))
  gy1 = max(4, round(9 * k))
  gr = max(1, round(3 * k))
  canvas = Image.alpha_composite(
      canvas,
      rounded_layer(
          size,
          (body_box[0] + gp, body_box[1] + gy0, body_box[2] - gp, body_box[1] + gy1),
          gr,
          fill=(255, 255, 255, 70),
      ),
  )
  canvas = Image.alpha_composite(
      canvas,
      rounded_layer(
          size, body_box, r, outline=edge + (255,), width=max(1, round(2 * k))
      ),
  )
  return canvas.convert("RGB")


def _get_button_base(base, size, state, cat, base_tag=None):
  key = (id(base), size, state, cat)
  cached = _BASE_CACHE.get(key)
  if cached is not None:
    return cached

  cache_file = None
  if base_tag:
    sig = _asset_signature()
    cache_file = os.path.join(
        cache_dir(),
        "ui",
        f"btn_{sig}_{base_tag}_{cat}_{size[0]}x{size[1]}_{state}.png",
    )
    if os.path.exists(cache_file):
      try:
        with Image.open(cache_file) as im:
          img = im.convert("RGB")
        _BASE_CACHE[key] = img
        return img
      except Exception:
        pass

  img = _render_button_base(base, size, state, cat)
  _BASE_CACHE[key] = img
  if cache_file:
    try:
      os.makedirs(os.path.dirname(cache_file), exist_ok=True)
      img.save(cache_file, "PNG")
    except OSError:
      pass
  return img


def render_button(base, label, size, state="normal", cat="num", base_tag=None):
  _tint, _alpha, _edge, _shadow, stroke = CATEGORIES[cat]
  W, H = size
  k = H / BTN_H
  depth = max(3, round(5 * k))
  pad = max(1, round(2 * k))
  shift = max(1, round(2 * k))
  top = {"normal": 0, "hover": 0, "pressed": depth - shift}[state]
  body_box = (pad, pad + top, W - pad, H - depth + top)
  bw, bh = body_box[2] - body_box[0], body_box[3] - body_box[1]

  img = _get_button_base(base, size, state, cat, base_tag=base_tag).copy()
  draw = ImageDraw.Draw(img)
  fs = max(12, round((48 if (len(label) == 1 and not label.isalnum()) else 34) * k))
  font = get_font(fs)
  sw = max(1, round(3 * k))
  min_fs = max(8, round(12 * k))
  margin = max(6, round(14 * k))
  while fs > min_fs:
    bbox = draw.textbbox((0, 0), label, font=font, stroke_width=sw)
    if bbox[2] - bbox[0] <= bw - margin:
      break
    fs -= 2
    font = get_font(fs)
  bbox = draw.textbbox((0, 0), label, font=font, stroke_width=sw)
  tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
  x = body_box[0] + (bw - tw) // 2 - bbox[0]
  y = body_box[1] + (bh - th) // 2 - bbox[1]
  draw.text(
      (x, y), label, font=font, fill="white", stroke_width=sw, stroke_fill=stroke
  )
  return img


def render_title(text, size=(330, 76)):
  bw, bh = 330, 76
  layer = Image.new("RGBA", (bw * SS, bh * SS), (0, 0, 0, 0))
  d = ImageDraw.Draw(layer)
  fs = 54 * SS
  font = get_font(fs)
  while fs > 20 * SS:
    bbox = d.textbbox((0, 0), text, font=font, stroke_width=8 * SS)
    if bbox[2] - bbox[0] <= (bw - 50) * SS:
      break
    fs -= 2 * SS
    font = get_font(fs)
  bbox = d.textbbox((0, 0), text, font=font, stroke_width=8 * SS)
  x = (bw * SS - (bbox[2] - bbox[0])) // 2 - bbox[0]
  y = (bh * SS - (bbox[3] - bbox[1])) // 2 - bbox[1]
  d.text(
      (x, y),
      text,
      font=font,
      fill=hex_rgb(DARK),
      stroke_width=8 * SS,
      stroke_fill=hex_rgb(DARK),
  )
  d.text(
      (x, y),
      text,
      font=font,
      fill="white",
      stroke_width=5 * SS,
      stroke_fill="white",
  )
  d.text((x, y), text, font=font, fill=hex_rgb(PINK))
  for cx, cy, rr, col in (
      (14, 18, 9, (255, 214, 64)),
      (bw - 14, 20, 7, (255, 214, 64)),
      (bw - 20, bh - 14, 10, (255, 150, 180)),
      (22, bh - 12, 6, (255, 150, 180)),
  ):
    draw_star(d, cx * SS, cy * SS, rr * SS, col, outline=hex_rgb(DARK))
  layer = layer.resize(size, Image.LANCZOS)
  out = Image.new("RGB", size, hex_rgb(BG))
  out.paste(layer, mask=layer.split()[3])
  return out


def render_avatar(base, d=70, bg=BG):
  n = d + 8
  bg_rgba = (0, 0, 0, 0) if bg is None else hex_rgb(bg) + (255,)
  out = Image.new("RGBA", (n, n), bg_rgba)
  out = Image.alpha_composite(
      out,
      rounded_layer((n, n), (0, 0, n, n), n // 2, fill=hex_rgb(DARK) + (255,)),
  )
  out = Image.alpha_composite(
      out,
      rounded_layer(
          (n, n), (2, 2, n - 2, n - 2), (n - 4) // 2, fill=(255, 255, 255, 255)
      ),
  )
  inner = d - 4
  face = cover(base, (inner, inner)).convert("RGBA")
  out.paste(face, (6, 6), rounded_mask((inner, inner), inner // 2))
  return out if bg is None else out.convert("RGB")


def render_music_icon(on, d=46):
  s = SS
  big = d * s
  img = Image.new("RGBA", (big, big), hex_rgb(BG) + (255,))
  dr = ImageDraw.Draw(img)
  fill = hex_rgb(PINK) if on else (150, 160, 185)
  dr.ellipse(
      [2 * s, 2 * s, big - 2 * s, big - 2 * s],
      fill=fill,
      outline=hex_rgb(DARK),
      width=3 * s,
  )
  cx, cy = big / 2, big / 2
  dr.ellipse(
      [cx - 11 * s, cy + 2 * s, cx + 1 * s, cy + 11 * s], fill="white"
  )
  dr.rectangle([cx - 2 * s, cy - 12 * s, cx + 1 * s, cy + 7 * s], fill="white")
  dr.polygon(
      [
          (cx + 1 * s, cy - 12 * s),
          (cx + 10 * s, cy - 6 * s),
          (cx + 1 * s, cy - 3 * s),
      ],
      fill="white",
  )
  if not on:
    dr.line(
        [(9 * s, big - 9 * s), (big - 9 * s, 9 * s)],
        fill=hex_rgb(DARK),
        width=5 * s,
    )
  return img.resize((d, d), Image.LANCZOS).convert("RGB")
