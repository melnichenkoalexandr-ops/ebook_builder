# -*- coding: utf-8 -*-
"""Извлечение книги из HTML/XHTML/EPUB.

Читаются заголовки (h1/h2 — разделы, h3+ — части), абзацы (<p>, <li>),
курсив/жирный, ссылки на примечания (<a href="#fn-12">) и сами примечания
(элементы с id «fn-12»). Служебные блоки (шапка, меню, обложка, подвал)
отбрасываются.
"""
from __future__ import annotations

import os
import re
import zipfile
from html.parser import HTMLParser
from typing import List, Optional, Tuple
from xml.etree import ElementTree as ET

from .model import Book, Block, Note, esc, ref

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input",
        "link", "meta", "param", "source", "track", "wbr"}
SKIP_TAGS = {"script", "style", "nav", "footer", "button"}
SKIP_HINT = re.compile(r"(cover|drawer|sheet|toast|topbar|backdrop|progress"
                       r"|skip|toolbar|menu|sidebar|breadcrumb|totop|icon)", re.I)
NOTES_TITLE = re.compile(
    r"^(примечания|примечание|сноски|сноска|notes|footnotes|endnotes|annotations)$",
    re.I)
FN_ID_RE = re.compile(r"^fn-?(\d+)$", re.I)
FN_HREF_RE = re.compile(r"#fn-?(\d+)", re.I)
SEP_CLASS_RE = re.compile(r"(^|\s)(sep|separator|divider)(\s|$)", re.I)
BLOCK_END = {"p", "h1", "h2", "h3", "h4", "h5", "h6", "li",
             "blockquote", "div", "dd", "dt", "figcaption"}


class _Parser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.blocks: List[Tuple[str, str]] = []   # (kind, html)
        self.notes: List[Tuple[int, str]] = []    # (n, html)
        self.title_text: List[str] = []
        self.author: Optional[str] = None
        self.skip_depth = 0
        self.note_depth = 0
        self.note_n = 0
        self.note_buf: List[str] = []
        self.drop_depth = 0          # глубина ненужного текста (номер ссылки)
        self.block_kind: Optional[str] = None
        self.block_buf: List[str] = []
        self.in_title = False
        self.skip_doc = False        # документ-обложка EPUB

    # ------------------------------------------------------------ служебное
    @staticmethod
    def _attrs(attrs) -> dict:
        return {k.lower(): (v or "") for k, v in attrs}

    @staticmethod
    def _skip(tag: str, a: dict) -> bool:
        if tag in SKIP_TAGS:
            return True
        hint = a.get("class", "") + " " + a.get("id", "") + " " + a.get("role", "")
        if SKIP_HINT.search(hint):
            return True
        et = a.get("epub:type", "") + " " + a.get("role", "")
        return bool(re.search(r"\b(cover|toc|landmarks|page-list|header|footer)\b",
                              et, re.I))

    def _inline(self, piece: str) -> None:
        if self.note_depth:
            self.note_buf.append(piece)
        elif self.block_kind:
            self.block_buf.append(piece)

    def _end_block(self) -> None:
        if self.block_kind is None:
            return
        text = "".join(self.block_buf)
        text = re.sub(r"[ \t]+", " ", text).strip()
        text = re.sub(r"<sup>(\[\[fn:\d+\]\])</sup>", r"\1", text)
        if text and not NOTES_TITLE.match(re.sub(r"<[^>]+>", "", text)):
            self.blocks.append((self.block_kind, text))
        self.block_kind = None
        self.block_buf = []

    def _start_block(self, kind: str) -> None:
        self._end_block()
        self.block_kind = kind
        self.block_buf = []

    def _end_note(self) -> None:
        html = "".join(self.note_buf)
        html = re.sub(r"<span class=\"note-n\">.*?</span>", "", html, flags=re.S)
        html = re.sub(r"<a [^>]*class=\"note-back\".*?</a>", "", html, flags=re.S)
        html = re.sub(r"<a></a>", "", html)
        html = re.sub(r"\s+", " ", html).strip()
        if html:
            self.notes.append((self.note_n, html))
        self.note_buf = []

    # ------------------------------------------------------------ события
    def handle_starttag(self, tag, attrs):
        a = self._attrs(attrs)

        if self.skip_depth:
            if tag not in VOID:
                self.skip_depth += 1
            return
        if self.drop_depth:
            if tag not in VOID:
                self.drop_depth += 1
            return

        if tag == "title":
            self.in_title = True
            return
        if tag == "meta" and a.get("name", "").lower() == "author" and a.get("content"):
            if not self.author:
                self.author = a["content"].strip()
            return
        if tag == "body" and re.search(r"\bcover\b", a.get("epub:type", ""), re.I):
            self.skip_doc = True
        if tag in SKIP_TAGS or self.skip_doc or self._skip(tag, a):
            if tag not in VOID:
                self.skip_depth = 1
            return

        if self.note_depth:
            # ---- внутри примечания
            href = a.get("href", "") if tag == "a" else ""
            mh = FN_HREF_RE.search(href)
            drop_a = tag == "a" and bool(
                mh or "fnref" in href or "note-back" in a.get("class", ""))
            if tag not in VOID and not drop_a:
                self.note_depth += 1
            if drop_a:
                if mh:
                    self.note_buf.append(ref(mh.group(1)))
                self.drop_depth = 1
                return
            if tag in ("em", "i"):
                self.note_buf.append("<em>")
            elif tag in ("strong", "b"):
                self.note_buf.append("<strong>")
            elif tag == "br":
                self.note_buf.append("<br>")
            elif tag == "sup":
                self.note_buf.append("<sup>")
            elif tag == "a":
                self.note_buf.append('<a href="%s">' % esc(href))
            return

        # ---- примечание начинается здесь
        m = FN_ID_RE.match(a.get("id", ""))
        if m:
            self._end_block()
            self.note_depth = 1
            self.note_n = int(m.group(1))
            self.note_buf = []
            return

        # ---- ссылка-номер в основном тексте
        if tag == "a":
            mh = FN_HREF_RE.search(a.get("href", ""))
            if mh:
                self._inline(ref(mh.group(1)))
                self.drop_depth = 1
                return

        # ---- блоки
        if tag in ("p", "blockquote", "dd", "dt", "figcaption", "li"):
            self._start_block("p")
            return
        if tag in ("h1", "h2"):
            self._start_block("chapter")
            return
        if tag in ("h3", "h4", "h5", "h6"):
            self._start_block("part")
            return
        if tag == "div":
            self._end_block()
            if SEP_CLASS_RE.search(a.get("class", "")):
                self.blocks.append(("sep", ""))
            return
        if tag == "hr":
            self._end_block()
            self.blocks.append(("sep", ""))
            return
        if tag in ("em", "i"):
            self._inline("<em>")
        elif tag in ("strong", "b"):
            self._inline("<strong>")
        elif tag == "br":
            self._inline("<br>")
        elif tag == "sup":
            self._inline("<sup>")

    def handle_endtag(self, tag):
        if tag in VOID:
            return
        if self.skip_depth:
            self.skip_depth -= 1
            return
        if self.drop_depth:
            self.drop_depth -= 1
            return
        if self.note_depth:
            if tag in ("em", "i"):
                self.note_buf.append("</em>")
            elif tag in ("strong", "b"):
                self.note_buf.append("</strong>")
            elif tag == "sup":
                self.note_buf.append("</sup>")
            elif tag == "a":
                self.note_buf.append("</a>")
            self.note_depth -= 1
            if self.note_depth == 0:
                self._end_note()
            return
        if tag == "title":
            self.in_title = False
            return
        if tag in ("em", "i"):
            self._inline("</em>")
        elif tag in ("strong", "b"):
            self._inline("</strong>")
        elif tag == "sup":
            self._inline("</sup>")
        if tag in BLOCK_END:
            self._end_block()

    def handle_data(self, data):
        if self.skip_depth or self.drop_depth:
            return
        if self.in_title:
            self.title_text.append(data)
            return
        if not data.strip():
            if self.note_depth:
                self.note_buf.append(" ")
            elif self.block_kind:
                self.block_buf.append(" ")
            return
        if self.note_depth:
            self.note_buf.append(esc(data))
            return
        if self.block_kind is None:
            # текст вне абзаца (в обёртке без <p>) начинаем абзац сами
            self._start_block("p")
        self.block_buf.append(esc(data))


def _decode(data: bytes) -> str:
    m = re.search(rb"charset=[\"']?([\w-]+)", data[:2048], re.I)
    if m:
        try:
            return data.decode(m.group(1).decode("ascii", "ignore"))
        except (UnicodeDecodeError, LookupError):
            pass
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        try:
            return data.decode("cp1251")
        except UnicodeDecodeError:
            return data.decode("utf-8", errors="replace")


def _split_title(raw: str) -> Tuple[str, str]:
    raw = re.sub(r"\s+", " ", raw).strip()
    for sep in (" — ", " - ", " · ", " | ", " – "):
        if sep in raw:
            a, b = raw.split(sep, 1)
            return a.strip(), b.strip()
    return raw, ""


def _feed(docs: List[Tuple[str, str]]) -> _Parser:
    """docs: [(имя_документа, текст)] — в порядке чтения."""
    p = _Parser()
    for _, text in docs:
        p.skip_doc = False
        p.feed(text)
        p.close()
        p._end_block()
    return p


def _epub_docs(path: str) -> List[Tuple[str, str]]:
    zf = zipfile.ZipFile(path)
    container = ET.fromstring(zf.read("META-INF/container.xml"))
    rootfile = None
    for rf in container.iter():
        if rf.tag.endswith("rootfile"):
            rootfile = rf.get("full-path")
            break
    if not rootfile:
        raise ValueError("в EPUB не найден content.opf")
    opf = ET.fromstring(zf.read(rootfile))
    base = os.path.dirname(rootfile)
    hrefs = {}
    for el in opf.iter():
        if el.tag.endswith("item"):
            hrefs[el.get("id")] = el.get("href")
    spine = []
    for el in opf.iter():
        if el.tag.endswith("itemref"):
            href = hrefs.get(el.get("idref"))
            if href:
                spine.append(os.path.normpath(
                    os.path.join(base, href)).replace("\\", "/"))
    docs = []
    for href in spine:
        try:
            docs.append((href, _decode(zf.read(href))))
        except KeyError:
            continue
    return docs


def extract(path: str, *, title: Optional[str] = None, author: str = "",
            lang: str = "ru", **_) -> Book:
    ext = os.path.splitext(path)[1].lower()
    if ext == ".epub":
        docs = _epub_docs(path)
    else:
        docs = [(os.path.basename(path), _decode(open(path, "rb").read()))]

    p = _feed(docs)

    det_title, det_author = _split_title("".join(p.title_text))
    book = Book(title=title or det_title,
                author=author or det_author or (p.author or ""),
                lang=lang)

    for kind, html in p.blocks:
        if kind == "sep":
            book.blocks.append(Block(kind="sep", html=""))
        else:
            book.blocks.append(Block(kind=kind, html=html))
    seen = set()
    for n, html in p.notes:
        if n and n not in seen:
            seen.add(n)
            book.notes.append(Note(n=n, html=html))
    book.notes.sort(key=lambda x: x.n)
    return book
