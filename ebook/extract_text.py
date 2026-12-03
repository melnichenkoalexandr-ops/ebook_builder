# -*- coding: utf-8 -*-
"""Извлечение книги из обычного текста (.txt, .md).

Абзацы разделяются пустой строкой (или форм-фидом \\f — границей страницы).
Заголовки: markdown «#» / «##», строки вида «Глава 5», либо одиночная короткая
строка без знака конца предложения, за которой следует длинный абзац.
Примечания: абзац вида «[n] …» с номерами, идущими подряд с единицы.
Номера страниц: одноразрядные строки сразу после \\f — отбрасываются.
"""
from __future__ import annotations

import re
from typing import List, Optional, Tuple

from .model import Book, Block, Note, esc

BOMS = ((b"\xef\xbb\xbf", "utf-8-sig"), (b"\xff\xfe", "utf-16"),
        (b"\xfe\xff", "utf-16"))

HEADING_RE = re.compile(
    r"^(глава|главе|части|часть|раздел|chapter|part|section|essay)\b", re.I)
NOTE_RE = re.compile(r"^\[(\d+)\]\s+(.*)$", re.S)
MD_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$", re.S)
STAR_EM_RE = re.compile(r"\*([^\s*][^*\n]*?)\*")
UNDER_EM_RE = re.compile(r"_([^_\n]+)_")


def _read(path: str) -> str:
    data = open(path, "rb").read()
    for bom, enc in BOMS:
        if data.startswith(bom):
            return data.decode(enc)
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        pass
    try:
        return data.decode("cp1251")
    except UnicodeDecodeError:
        return data.decode("utf-8", errors="replace")


def _markup(s: str) -> str:
    """*курсив* и _курсив_ → <em>, остальное экранируется."""
    s = esc(s)
    s = STAR_EM_RE.sub(r"<em>\1</em>", s)
    s = UNDER_EM_RE.sub(r"<em>\1</em>", s)
    return s


def _looks_like_heading(s: str, nxt: Optional[str]) -> bool:
    if len(s) > 90:
        return False
    if s.endswith((".", ",", ";", ":", "!", "?", "…", "—")):
        return False
    if HEADING_RE.match(s):
        return True
    if nxt is None or len(nxt) < 60:
        return False
    if len(s) > 60 and len(nxt) < 3 * len(s):
        return False
    # заголовок обычно начинается с заглавной буквы
    return bool(re.match(r"^[А-ЯЁA-Z«\"]", s))


def extract(path: str, *, title: Optional[str] = None, author: str = "",
            lang: str = "ru", **_) -> Book:
    text = _read(path).replace("\r\n", "\n").replace("\r", "\n")

    # страницы через form feed: одноразрядная строка в начале страницы — номер
    paras: List[str] = []
    for ci, chunk in enumerate(text.split("\f")):
        ps = [p.strip() for p in re.split(r"\n[ \t]*\n", chunk)]
        ps = [p for p in ps if p]
        for pi, p in enumerate(ps):
            if ci > 0 and pi == 0 and p.isdigit() and len(p) <= 4:
                continue
            paras.append(p)

    # файл без пустых строк: строки в конце короче 100 знаков → каждая строка абзац
    if len(paras) <= 2 and text.count("\n") > 5:
        lines = [l.strip() for l in paras[0].split("\n") if l.strip()] if paras else []
        if lines:
            avg = sum(len(l) for l in lines) / len(lines)
            if avg < 100:
                paras = lines

    # схлопываем переносы внутри абзаца (кроме markdown-заголовков)
    paras = [p if MD_RE.match(p) else re.sub(r"\s*\n\s*", " ", p) for p in paras]
    paras = [p for p in paras if p]

    # заголовок книги — первая короткая строка без знака конца предложения
    if title is None and paras and len(paras) > 1:
        first = paras[0]
        if (len(first) <= 100 and "\n" not in first
                and not first.endswith((".", ",", ";", ":", "!", "?"))
                and len(paras[1]) > len(first)):
            title = first
            paras = paras[1:]

    # строка с именем автора (если оно известно) — не текст книги
    if author and paras and paras[0].strip().lower() == author.strip().lower():
        paras = paras[1:]

    book = Book(title=title or "", author=author, lang=lang)
    blocks: List[Block] = []
    notes: List[Note] = []

    for i, p in enumerate(paras):
        nxt = paras[i + 1] if i + 1 < len(paras) else None

        m = NOTE_RE.match(p)
        if m and int(m.group(1)) == len(notes) + 1:
            notes.append(Note(n=int(m.group(1)), html=_markup(m.group(2).strip())))
            continue

        md = MD_RE.match(p)
        if md:
            level = len(md.group(1))
            body = md.group(2).strip()
            if not body:
                continue
            kind = "chapter" if level == 1 else "part"
            blocks.append(Block(kind=kind, html=esc(body)))
            continue

        if re.fullmatch(r"\d{1,4}", p):
            blocks.append(Block(kind="part", html=esc(p)))
            continue

        if _looks_like_heading(p, nxt):
            blocks.append(Block(kind="chapter", html=esc(p)))
            continue

        blocks.append(Block(kind="p", html=_markup(p)))

    book.blocks = blocks
    book.notes = notes
    return book
