# -*- coding: utf-8 -*-
"""Общая разметка: чистка текста и группировка блоков книги в разделы."""
from __future__ import annotations

import re
from typing import List

from .model import Book, CHAPTER, PART, SEPARATOR, DATE


def strip_tags(s: str) -> str:
    return re.sub(r"<[^>]+>", "", s)


def tidy(text: str) -> str:
    """Мелкая типографская чистка артефактов источника."""
    text = re.sub(r"([^<])\s+:", r"\1:", text)          # пробел перед двоеточием
    text = re.sub(r"\.\s*—$", ".", text)                # висячее тире после точки
    text = re.sub(r"<em>\s+", "<em>", text)             # лишний пробел внутри курсива
    text = re.sub(r"\s+</em>", "</em> ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


DATE_RE = re.compile(r"^\d{4}\s+года,\s+\d{1,2}\s+[а-яё]+\.?$", re.I)
DAY_RE = re.compile(r"^\d{1,2}\s+[а-яё]+\.?(?:\s+\d{4}\s+года)?$", re.I)
PLACE_RE = re.compile(r"^[А-ЯЁA-Z][а-яёa-z\-]+\.$")


def is_day(s: str) -> bool:
    return bool(s) and (bool(DATE_RE.match(s)) or bool(DAY_RE.match(s)))


def is_dateline(s: str, prev: str, nxt: str) -> bool:
    """Дата («1855 года, 3 декабря.») или подпись («Севастополь.»)."""
    if is_day(s):
        return True
    if PLACE_RE.match(s) and len(s) <= 40:
        if is_day(strip_tags(nxt) if nxt else ""):
            return True
        if is_day(strip_tags(prev) if prev else ""):
            return True
    return False


def is_sep(s: str) -> bool:
    return bool(re.fullmatch(r"[—–-]{3,}", s)) or bool(re.fullmatch(r"\.{10,}", s))


def part_num(text: str):
    """Номер части, если заголовок — просто число."""
    plain = strip_tags(text).strip()
    if plain.isdigit() and len(plain) <= 4:
        return int(plain)
    return None


def group_stories(book: Book) -> List[dict]:
    """Собирает плоский список блоков в разделы: рассказы -> части -> абзацы.

    Возвращает [{"title","anchor","parts":[{"num","anchor","items"}]}],
    где items — ("sep",None) | ("date",html) | ("p",(html,[классы])).
    """
    stories: List[dict] = []
    cur_story = None
    cur_part = None

    def ensure_story():
        nonlocal cur_story, cur_part
        if cur_story is None:
            cur_story = {"title": book.title, "anchor": "", "parts": []}
            stories.append(cur_story)
        return cur_story

    def ensure_part():
        nonlocal cur_part
        ensure_story()
        if cur_part is None:
            cur_part = {"num": None, "anchor": "", "paragraphs": []}
            cur_story["parts"].append(cur_part)
        return cur_part

    for blk in book.blocks:
        if blk.kind == SEPARATOR:
            ensure_part()["paragraphs"].append(("", SEPARATOR))
            continue
        text = tidy(blk.html)
        if not text:
            continue
        if blk.kind == CHAPTER:
            cur_story = {"title": strip_tags(text), "anchor": blk.anchor, "parts": []}
            stories.append(cur_story)
            cur_part = None
        elif blk.kind == PART:
            ensure_story()
            cur_part = {"num": part_num(text), "anchor": blk.anchor, "paragraphs": []}
            cur_story["parts"].append(cur_part)
        else:
            ensure_part()["paragraphs"].append((text, blk.kind))

    # классификация абзацев: разделитель / подпись даты / обычный абзац
    for st in stories:
        for part in st["parts"]:
            paras = part["paragraphs"]
            out = []
            for i, (text, kind) in enumerate(paras):
                plain = strip_tags(text)
                prev = strip_tags(paras[i - 1][0]) if i else ""
                nxt = strip_tags(paras[i + 1][0]) if i + 1 < len(paras) else ""
                if kind == SEPARATOR or is_sep(plain):
                    out.append(("sep", None))
                elif kind == DATE or is_dateline(plain, prev, nxt):
                    out.append(("date", text))
                else:
                    classes = []
                    if plain.startswith("—"):
                        classes.append("dialog")
                    out.append(("p", (text, classes)))
            # первый абзац раздела — без отступа
            for item in out:
                if item[0] == "p":
                    if "dialog" not in item[1][1]:
                        item[1][1].append("first")
                    break
            part["items"] = out
            del part["paragraphs"]

    # первый абзац рассказа — с буквицей
    for st in stories:
        done = False
        for part in st["parts"]:
            for i, item in enumerate(part["items"]):
                if item[0] == "p" and not done:
                    text, classes = item[1]
                    if not strip_tags(text).startswith("—"):
                        part["items"][i] = ("p", (text, classes + ["opening"]))
                    done = True
                elif item[0] == "p":
                    done = True

    # запасные якоря, если в книге не было заголовков
    for i, st in enumerate(stories, 1):
        if not st["anchor"]:
            st["anchor"] = "s%d" % i
        for j, part in enumerate(st["parts"], 1):
            if part["num"] is not None and not part["anchor"]:
                part["anchor"] = "%s-%d" % (st["anchor"], j)

    return stories
