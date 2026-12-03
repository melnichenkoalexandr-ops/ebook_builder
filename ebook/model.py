# -*- coding: utf-8 -*-
"""Внутренняя модель книги: блоки текста, примечания, служебные функции."""
from __future__ import annotations

import html as _html
import re
from dataclasses import dataclass, field
from typing import List, Optional

# Токен ссылки на примечание. Извлекатели вставляют его в текст,
# рендереры превращают в <sup> со ссылкой на примечание.
FN_TOKEN = "[[fn:{n}]]"

# Виды блоков
CHAPTER = "chapter"   # заголовок рассказа / главы
PART = "part"         # подзаголовок (номер части)
PARAGRAPH = "p"       # абзац
SEPARATOR = "sep"     # разделитель * * * или ———
DATE = "date"         # дата / подпись в конце главы


def esc(text: str) -> str:
    """Экранирование для HTML (кавычки не нужны, текст уже наш)."""
    return _html.escape(text, quote=False)


def ref(n) -> str:
    """Токен ссылки на примечание номер n."""
    return FN_TOKEN.format(n=n)


def detokenize(html_text: str, notes_by_n: dict, seen: set) -> str:
    """Заменяет [[fn:N]] на ссылку на примечание (id — только у первой ссылки)."""

    def repl(m):
        n = m.group(1)
        key = "fnref-%s" % n
        attrs = ' href="#fn-%s"' % n
        if key not in seen:
            seen.add(key)
            attrs += ' id="%s"' % key
        return '<sup class="fn"><a%s>%s</a></sup>' % (attrs, n)

    return re.sub(r"\[\[fn:(\d+)\]\]", repl, html_text)


@dataclass
class Block:
    kind: str = PARAGRAPH
    html: str = ""
    anchor: str = ""


@dataclass
class Note:
    n: int = 0
    html: str = ""


@dataclass
class Book:
    title: str = "Книга"
    author: str = ""
    lang: str = "ru"
    subtitle: str = ""
    blocks: List[Block] = field(default_factory=list)
    notes: List[Note] = field(default_factory=list)

    # ---------------------------------------------------------------- helpers
    @property
    def chapters(self) -> List[Block]:
        return [b for b in self.blocks if b.kind == CHAPTER]

    @property
    def parts(self) -> List[Block]:
        return [b for b in self.blocks if b.kind == PART]

    @property
    def paragraphs(self) -> List[Block]:
        return [b for b in self.blocks if b.kind == PARAGRAPH]

    def note_by_n(self, n) -> Optional[Note]:
        for note in self.notes:
            if note.n == int(n):
                return note
        return None

    def finalize(self) -> "Book":
        """Проставляет якоря глав/частей и убирает дубли номеров примечаний."""
        chapter_i = 0
        part_i = 0
        for block in self.blocks:
            if block.kind == CHAPTER:
                chapter_i += 1
                part_i = 0
                block.anchor = "c%d" % chapter_i
            elif block.kind == PART:
                part_i += 1
                block.anchor = "c%d-%d" % (chapter_i, part_i)
        # примечания: убираем дубли номеров, сортируем по номеру
        uniq = {}
        for note in self.notes:
            if note.n and note.n not in uniq:
                uniq[note.n] = note
        self.notes = [uniq[k] for k in sorted(uniq)]
        return self
