# -*- coding: utf-8 -*-
"""Извлечение текста и структуры из PDF (PyMuPDF).

Режимы заголовков (--heading-mode):
  auto    — жирный крупный шрифт: >=20pt заголовок книги, >=15pt глава,
            короткая жирная цифра у левого поля — номер части (как в исходном PDF);
  size    — по кеглю: >=13pt короткая строка — глава, цифра — часть;
  bold    — любая короткая жирная строка — глава;
  isolate — короткая строка, отбитая сверху большим интервалом, — глава.

Режимы примечаний (--footnotes):
  auto    — раздел с примечаниями в нижней половине страницы: строка вида
            «[n] …» у левого поля, номера по порядку;
  brackets— любая строка «[n] …» у левого поля с новым номером;
  none    — примечания не выделять, ссылки оставить текстом.
"""
from __future__ import annotations

import re
from typing import List, Optional, Tuple

import pymupdf

from .model import Book, Block, Note, esc, ref

FN_LINE_RE = re.compile(r"^\[(\d+)\]")
FN_REF_RE = re.compile(r"^\[(\d+)\]$")


def _runs_to_html(runs: List[Tuple[str, Optional[str]]]) -> str:
    merged: List[List] = []
    for text, style in runs:
        if not text:
            continue
        if merged and merged[-1][1] == style:
            merged[-1][0] += text
        else:
            merged.append([text, style])
    out = []
    for text, style in merged:
        if style == "br":
            out.append("<br>")
            continue
        t = esc(text)
        if style == "i":
            out.append("<em>%s</em>" % t)
        elif style == "fn":
            out.append(ref(t))
        else:
            out.append(t)
    return re.sub(r"[ \t]+", " ", "".join(out)).strip()


def _line_runs(spans, allow_fn: bool) -> List[Tuple[str, Optional[str]]]:
    runs: List[Tuple[str, Optional[str]]] = []
    for s in spans:
        text = s["text"]
        if not text:
            continue
        if allow_fn:
            m = re.match(r"^\[(\d+)\]", text)
            if m:                       # ссылка на примечание внутри строки
                runs.append((m.group(1), "fn"))
                rest = text[m.end():]
                if rest:
                    runs.append((rest, "i" if "Ita" in s["font"] else None))
                continue
        style = "i" if "Ita" in s["font"] else None
        runs.append((text, style))
    return runs


def _append_runs(target: dict, spans, allow_fn: bool, strip_leading: bool = False) -> None:
    runs = _line_runs(spans, allow_fn)
    if not runs:
        return
    if strip_leading:
        runs[0] = (runs[0][0].lstrip(), runs[0][1])
    if not target["runs"]:
        target["runs"].extend(runs)
        return
    prev_text, prev_style = target["runs"][-1]
    prev_text = prev_text.rstrip()
    target["runs"][-1] = (prev_text, prev_style)
    first_text, first_style = runs[0]
    if prev_text.endswith("-"):
        first_text = first_text.lstrip()       # перенос через дефис: без пробела
    else:
        first_text = " " + first_text.lstrip() if first_text.strip() else " "
    runs[0] = (first_text, first_style)
    target["runs"].extend(runs)


def _heading_kind(plain: str, bold: bool, size: float, x0: float, x1: float,
                  gap_above: Optional[float], mode: str, page_w: float) -> Optional[str]:
    text = plain.strip()
    short = len(text) <= 100
    digits = text.isdigit() and len(text) <= 4
    if mode == "auto":
        if bold and size >= 20:
            return "title"
        if bold and size >= 15:
            return "chapter"
        if bold and 10.5 <= size <= 12 and digits and x1 < 120:
            return "part"
        return None
    if mode == "size":
        if digits and size >= 10.5 and x1 < page_w * 0.35:
            return "part"
        if size >= 13 and short:
            return "title" if size >= 20 else "chapter"
        return None
    if mode == "bold":
        if digits and bold:
            return "part"
        if bold and short:
            return "title" if size >= 20 else "chapter"
        return None
    if mode == "isolate":
        if digits and gap_above is not None and gap_above >= 20:
            return "part"
        if short and gap_above is not None and gap_above >= 34:
            return "title" if size >= 20 else "chapter"
        return None
    return None


def extract(path: str, *, title: Optional[str] = None, author: str = "",
            lang: str = "ru", heading_mode: str = "auto",
            footnote_mode: str = "auto", **_) -> Book:
    doc = pymupdf.open(path)
    book = Book(title=title or "", author=author, lang=lang)

    blocks: List[Block] = []
    footnotes: List[dict] = []
    title_got = bool(title)

    cur = None            # текущий абзац {"runs": [...]}
    cur_fn = None         # текущее примечание {"n": int, "runs": [...]}
    prev = None           # предыдущая строка {"y","x1","page"}
    fn_prev = None
    fn_mode = False
    fn_started = False    # раздел примечаний уже встречался
    seen_notes: set = set()

    def flush_body():
        nonlocal cur
        if cur is not None:
            html = _runs_to_html(cur["runs"])
            if html:
                blocks.append(Block(kind="p", html=html))
            cur = None

    def flush_fn():
        nonlocal cur_fn
        if cur_fn is not None:
            html = _runs_to_html(cur_fn["runs"])
            if html:
                footnotes.append({"n": cur_fn["n"], "html": html})
            cur_fn = None

    for pno, page in enumerate(doc):
        page_w = page.rect.width
        page_h = page.rect.height
        lines = []
        for block in page.get_text("dict")["blocks"]:
            lines.extend(block.get("lines", []))

        # первая страница — обычно титул или пустая обложка
        if pno == 0:
            texts = ["".join(s["text"] for s in ln["spans"]).strip() for ln in lines]
            big = any(any("Bol" in s["font"] and s["size"] >= 14
                          for s in ln["spans"]) for ln in lines)
            if big or len([t for t in texts if t]) <= 6:
                continue

        for line in lines:
            spans = line["spans"]
            if not spans:
                continue
            plain = "".join(s["text"] for s in spans)
            if not plain.strip():
                continue
            bold = any("Bol" in s["font"] for s in spans)
            size = max(s["size"] for s in spans)
            x0, y0, x1 = line["bbox"][0], line["bbox"][1], line["bbox"][2]
            gap_above = None if prev is None or prev["page"] != pno else y0 - prev["y"]

            kind = _heading_kind(plain, bold, size, x0, x1, gap_above,
                                 heading_mode, page_w)
            if kind == "title":
                flush_body()
                if not title_got:
                    book.title = plain.strip()
                    title_got = True
                else:
                    blocks.append(Block(kind="chapter", html=esc(plain.strip())))
                prev = None
                continue
            if kind == "chapter":
                flush_body()
                blocks.append(Block(kind="chapter", html=esc(plain.strip())))
                prev = None
                continue
            if kind == "part":
                flush_body()
                blocks.append(Block(kind="part", html=esc(plain.strip())))
                prev = None
                continue

            m = FN_LINE_RE.match(plain.strip())
            fn_x = x0 < max(60.0, page_w * 0.12)   # левое поле полосы

            # начало раздела с примечаниями
            if footnote_mode != "none" and not fn_mode and m and fn_x:
                n = int(m.group(1))
                low = y0 > page_h * 0.55           # нижняя половина полосы
                late = pno >= doc.page_count * 0.5  # вторая половина книги
                seq = n == len(footnotes) + 1       # номера идут подряд
                if footnote_mode == "auto":
                    start = seq and late and (low or fn_started)
                else:                               # brackets
                    start = seq
                if start:
                    flush_body()
                    prev = None
                    fn_mode = True
                    fn_started = True

            if fn_mode:
                if m and fn_x and int(m.group(1)) not in seen_notes:
                    flush_fn()
                    n = int(m.group(1))
                    seen_notes.add(n)
                    cur_fn = {"n": n, "runs": []}
                    fn_prev = {"y": y0, "x1": x1, "page": pno}
                    rest = plain.strip()[len(m.group(0)):].lstrip()
                    if rest:
                        cur_fn["runs"].append((rest, None))
                    continue
                if (not m and y0 < page_h * 0.18
                        and (fn_prev is None or fn_prev["page"] != pno)):
                    # начало новой полосы без номера примечания — блок кончился
                    fn_mode = False
                    flush_fn()
                    prev = None
                else:
                    if cur_fn is None:
                        prev = {"y": y0, "x1": x1, "page": pno}
                        continue
                    gap = None if fn_prev is None or fn_prev["page"] != pno else y0 - fn_prev["y"]
                    if gap is not None and gap > 23:
                        cur_fn["runs"].append(("", "br"))
                    _append_runs(cur_fn, spans, allow_fn=False)
                    fn_prev = {"y": y0, "x1": x1, "page": pno}
                    continue

            # номер страницы вверху полосы — пропускаем, не ломая абзацы
            stripped = plain.strip()
            if stripped.isdigit() and len(stripped) <= 4 and y0 < page_h * 0.18:
                if prev is not None:
                    prev = {"y": y0, "x1": prev["x1"], "page": prev["page"]}
                continue

            # обычный текст: новый абзац или продолжение
            is_new = True
            if cur is not None and prev is not None:
                if prev["page"] != pno:
                    is_new = prev["x1"] < page_w * 0.84
                else:
                    is_new = (y0 - prev["y"]) > 23
            if is_new:
                flush_body()
                cur = {"runs": []}
            _append_runs(cur, spans, allow_fn=footnote_mode != "none")
            prev = {"y": y0, "x1": x1, "page": pno}

    if fn_mode:
        flush_fn()
    flush_body()

    book.blocks = blocks
    book.notes = [Note(n=f["n"], html=f["html"]) for f in footnotes]
    if not book.title:
        book.title = title or ""
    return book
