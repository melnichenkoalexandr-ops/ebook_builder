# -*- coding: utf-8 -*-
"""Типографская обложка для EPUB (Pillow): тёмный градиент, золото, рамка."""
from __future__ import annotations

import math
import random
from typing import List, Optional

from PIL import Image, ImageDraw, ImageFont

from .model import Book

W, H = 1200, 1600

# шрифты по умолчанию (Windows, macOS, Linux) — первый найденный
SERIF = [r"C:\Windows\Fonts\pala.ttf", r"C:\Windows\Fonts\times.ttf",
         "/System/Library/Fonts/Supplemental/Palatino.ttc",
         "/usr/share/fonts/truetype/texgyre/texgyrepagella-regular.otf",
         "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
         "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf"]
SERIF_I = [r"C:\Windows\Fonts\palai.ttf", r"C:\Windows\Fonts\timesi.ttf",
           "/System/Library/Fonts/Supplemental/Palatino Italic.ttc",
           "/usr/share/fonts/truetype/texgyre/texgyrepagella-italic.otf",
           "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Italic.ttf",
           "/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf"]
SANS = [r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\arial.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"]

GOLD = (201, 168, 106)
GOLD_SOFT = (154, 124, 75)
INK = (233, 225, 208)
INK_SOFT = (215, 205, 186)
MUTED = (146, 136, 118)


def _font(candidates: List[str], size: int) -> ImageFont.FreeTypeFont:
    for path in candidates:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    raise RuntimeError(
        "не найден ни один шрифт из списка; положите файл шрифта рядом "
        "или отредактируйте списки SERIF/SERIF_I/SANS в ebook/cover.py")


def _title_lines(title: str) -> List[str]:
    words = title.split()
    if len(words) <= 2:
        return words
    best = None
    for k in range(1, len(words)):
        a, b = " ".join(words[:k]), " ".join(words[k:])
        score = max(len(a), len(b))
        if best is None or score < best[0]:
            best = (score, k)
    return [" ".join(words[:best[1]]), " ".join(words[best[1]:])]


def render(book: Book, path: str, *, subtitle: str = "",
           seed: int = 7) -> str:
    """Рисует обложку и сохраняет её в path (JPEG)."""
    random.seed(seed)
    try:
        import numpy as np
        has_np = True
    except ImportError:
        has_np = False

    # --- фон: вертикальный градиент + тёплое свечение + виньетка + зерно
    if has_np:
        import numpy as np
        y = np.linspace(0, 1, H)[:, None]
        base = np.zeros((H, W, 3), dtype=np.float32)
        for i, (c0, c1) in enumerate(((11, 18), (10, 15), (8, 11))):
            base[:, :, i] = (c0 * (1 - y) + c1 * y)[:, 0][:, None]
        xx, yy = np.meshgrid(np.arange(W), np.arange(H))
        glow = np.exp(-(((xx - W / 2) / 620) ** 2 + ((yy - H * 0.34) / 520) ** 2))
        for i, c in enumerate((30, 26, 19)):
            base[:, :, i] += glow * c
        r = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2
                    + ((yy - H / 2) / (H * 0.62)) ** 2)
        base *= np.clip(1.06 - 0.36 * r ** 2, 0, 1)[:, :, None]
        rng = np.random.default_rng(seed)
        base += rng.normal(0, 3.1, (H, W, 1))
        img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), "RGB")
    else:
        img = Image.new("RGB", (W, H), (14, 12, 9))
        img = _gradient(img)

    draw = ImageDraw.Draw(img)

    # --- рамка
    m = 56
    draw.rectangle([m, m, W - m, H - m], outline=(44, 38, 28), width=1)
    draw.rectangle([m + 11, m + 11, W - m - 11, H - m - 11],
                   outline=(30, 26, 19), width=1)

    def text_width(f, s, tracking=0.0):
        return sum(draw.textlength(ch, font=f) + tracking for ch in s) - tracking

    def tracked(x, y0, s, f, fill, tracking=0.0):
        w = text_width(f, s, tracking)
        x -= w / 2
        for ch in s:
            draw.text((x, y0), ch, font=f, fill=fill)
            x += draw.textlength(ch, font=f) + tracking
        return w

    def diamond(cx, cy, size, fill):
        draw.polygon([(cx, cy - size), (cx + size, cy),
                      (cx, cy + size), (cx - size, cy)], fill=fill)

    def hairlines(cy, half=170, gap=44):
        draw.line([(W / 2 - half, cy), (W / 2 - gap, cy)], fill=(58, 49, 34), width=1)
        draw.line([(W / 2 + gap, cy), (W / 2 + half, cy)], fill=(58, 49, 34), width=1)

    # --- автор
    if book.author:
        tracked(W / 2, 168, book.author.upper(), _font(SANS, 27), GOLD, tracking=12)

    # --- орнамент над заголовком
    diamond(W / 2, 232, 5, GOLD_SOFT)
    hairlines(232, 120, 26)

    # --- заголовок (1–2 строки, вторая — курсивом)
    lines = _title_lines(book.title) or ["Книга"]
    maxw = W - 260
    if len(lines) == 1:
        f1 = _font(SERIF, 112)
        w1 = text_width(f1, lines[0], 0.5)
        if w1 > maxw:
            f1 = _font(SERIF, max(40, int(112 * maxw / w1)))
        tracked(W / 2, 680, lines[0], f1, INK, tracking=0.5)
    else:
        f1 = _font(SERIF, 112)
        f2 = _font(SERIF_I, 118)
        w1 = text_width(f1, lines[0], 0.5)
        w2 = text_width(f2, lines[1], 0.5)
        factor = min(1.0, maxw / max(w1, 1), maxw / max(w2, 1))
        if factor < 1.0:
            f1 = _font(SERIF, max(40, int(112 * factor)))
            f2 = _font(SERIF_I, max(40, int(118 * factor)))
        tracked(W / 2, 640 - 96, lines[0], f1, INK, tracking=0.5)
        tracked(W / 2, 758, lines[1], f2, INK_SOFT, tracking=0.5)

    # --- линейка и подзаголовок
    hairlines(940, 250, 46)
    diamond(W / 2, 940, 6, GOLD)
    if subtitle:
        tracked(W / 2, 992, subtitle.upper(), _font(SANS, 25), MUTED, tracking=9)

    # --- нижняя марка
    tracked(W / 2, H - 168, "НОЧНОЕ ИЗДАНИЕ", _font(SANS, 19),
            (94, 86, 71), tracking=8)
    diamond(W / 2, H - 120, 4, (74, 64, 46))

    img.save(path, quality=92, optimize=True, progressive=True)
    return path


def _gradient(img: Image.Image) -> Image.Image:
    """Простой вертикальный градиент, если нет numpy."""
    draw = ImageDraw.Draw(img)
    for row in range(H):
        t = row / H
        c = (int(11 + 7 * t), int(10 + 5 * t), int(8 + 3 * t))
        draw.line([(0, row), (W, row)], fill=c)
    return img
