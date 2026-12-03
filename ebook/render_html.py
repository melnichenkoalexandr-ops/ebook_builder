# -*- coding: utf-8 -*-
"""Рендер книги в однофайловую HTML-книгу (ночная тема)."""
from __future__ import annotations

from typing import Optional

from . import theme
from .layout import group_stories, strip_tags
from .model import Book, esc, detokenize


def _toc_html(stories) -> str:
    rows = []
    for i, st in enumerate(stories, 1):
        anchor = st["anchor"]
        idx = theme.roman(i) if i <= 20 else str(i)
        rows.append(
            '<li class="toc-story">\n'
            '  <a class="toc-link" href="#%s" data-spy="%s">'
            '<span class="toc-index">%s</span><span class="toc-title">%s</span></a>'
            % (anchor, anchor, idx, esc(st["title"]))
        )
        chips = [p for p in st["parts"] if p["num"] is not None and p["anchor"]]
        if chips:
            rows.append('  <div class="toc-parts">%s</div>' % "".join(
                '<a class="chip" href="#%s" data-spy="%s">%d</a>'
                % (p["anchor"], p["anchor"], p["num"]) for p in chips))
        rows.append("</li>")
    return "\n".join(rows)


def _items_html(items, detok) -> str:
    buf = []
    i = 0
    while i < len(items):
        kind, val = items[i]
        if kind == "sep":
            buf.append('<div class="sep" role="separator" aria-hidden="true">'
                       '<span class="diamond"></span></div>')
            i += 1
        elif kind == "date":
            dates = []
            while i < len(items) and items[i][0] == "date":
                dates.append(detok(items[i][1]))
                i += 1
            buf.append('<div class="datelines">%s</div>'
                       % "".join("<p>%s</p>" % d for d in dates))
        else:
            text, classes = val
            klass = ' class="%s"' % " ".join(classes) if classes else ""
            buf.append("<p%s>%s</p>" % (klass, detok(text)))
            i += 1
    return "\n".join(buf)


def _stories_html(stories, detok) -> str:
    secs = []
    for st in stories:
        body_parts = []
        for part in st["parts"]:
            if part["num"] is not None and part["anchor"]:
                body_parts.append(
                    '<h3 class="part" id="%s" data-spy="%s"><span>%d</span></h3>'
                    % (part["anchor"], part["anchor"], part["num"]))
            body_parts.append(_items_html(part["items"], detok))
        secs.append(
            '<section class="story" id="%s" data-spy="%s" aria-labelledby="%s-title">\n'
            '  <header class="story-head">\n'
            '    <div class="story-mark" aria-hidden="true"><span class="line"></span>'
            '<span class="diamond"></span><span class="line"></span></div>\n'
            '    <h2 id="%s-title">%s</h2>\n'
            '  </header>\n'
            '  <div class="prose">\n%s\n  </div>\n'
            '</section>' % (st["anchor"], st["anchor"], st["anchor"],
                            st["anchor"], esc(st["title"]),
                            "\n".join(body_parts)))
    return "\n".join(secs)


def _notes_html(book: Book) -> str:
    items = []
    for note in book.notes:
        items.append(
            '<li id="fn-%d"><span class="note-n">%d</span>'
            '<div class="note-text">%s <a class="note-back" href="#fnref-%d" '
            'aria-label="Вернуться к тексту">↩</a></div></li>'
            % (note.n, note.n, note.html, note.n))
    return "\n".join(items)


def render(book: Book, *, theme_name: str = "night", key: str = "eb",
           subtitle: str = "", description: Optional[str] = None) -> str:
    """Собирает HTML-книгу (строка)."""
    stories = group_stories(book)
    seen: set = set()

    def detok(s: str) -> str:
        return detokenize(s, {}, seen)

    if description is None:
        if book.author:
            description = "%s — %s. Электронное издание." % (book.title, book.author)
        else:
            description = "%s. Электронное издание." % book.title

    if book.notes:
        notes_section = (
            '<section class="notes" id="notes" aria-labelledby="notes-title">\n'
            '  <header class="story-head">\n'
            '    <div class="story-mark" aria-hidden="true"><span class="line"></span>'
            '<span class="diamond"></span><span class="line"></span></div>\n'
            '    <h2 id="notes-title">Примечания</h2>\n'
            '  </header>\n'
            '  <ol class="notes-list">\n%s\n  </ol>\n'
            '</section>' % _notes_html(book))
        notes_link = '<a href="#notes">Примечания</a>'
    else:
        notes_section = ""
        notes_link = ""

    first_anchor = stories[0]["anchor"] if stories else "top"

    return theme.render_document({
        "theme": theme_name,
        "lang": esc(book.lang),
        "title": esc(book.title),
        "author": esc(book.author),
        "subtitle": esc(subtitle),
        "desc": esc(description),
        "key": esc(key),
        "css": theme.CSS,
        "toc": _toc_html(stories),
        "stories": _stories_html(stories, detok),
        "notes_section": notes_section,
        "notes_link": notes_link,
        "cover_lines": theme.cover_title_lines(book.title),
        "first_anchor": first_anchor,
    })
