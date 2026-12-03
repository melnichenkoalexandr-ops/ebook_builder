# -*- coding: utf-8 -*-
"""Командная строка сборщика электронных книг."""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

from . import __version__, cover as cover_mod, render_epub, render_html
from .extract import FORMATS, extract


def _sanitize(name: str) -> str:
    name = re.sub(r'[\\/:*?"<>|]+', "", name).strip()
    return name or "book"


def build(input_path: str, *, outdir: str = None, title: str = None,
          author: str = "", subtitle: str = "", lang: str = "ru",
          description: str = None, fmt: str = "both", theme: str = "night",
          name: str = None, heading_mode: str = "auto",
          footnotes: str = "auto", with_cover: bool = True,
          key: str = "eb", dump_json: bool = False, quiet: bool = False):
    """Собирает книгу; возвращает список созданных файлов."""
    book = extract(input_path, title=title, author=author, lang=lang,
                   heading_mode=heading_mode, footnote_mode=footnotes)
    if not book.title:
        book.title = os.path.splitext(os.path.basename(input_path))[0]
    book.finalize()

    outdir = outdir or os.path.dirname(os.path.abspath(input_path)) or "."
    os.makedirs(outdir, exist_ok=True)
    base = _sanitize(name or book.title)

    written = []

    if fmt in ("html", "both"):
        html = render_html.render(book, theme_name=theme, key=key,
                                  subtitle=subtitle, description=description)
        path = os.path.join(outdir, base + ".html")
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(html)
        written.append(path)

    if fmt in ("epub", "both"):
        cover_path = None
        if with_cover:
            cover_path = os.path.join(outdir, "cover.jpg")
            try:
                cover_mod.render(book, cover_path, subtitle=subtitle)
            except RuntimeError as exc:
                print("обложка не создана: %s" % exc, file=sys.stderr)
                cover_path = None
        written.append(render_epub.render(book, outdir, name=base,
                                          cover_path=cover_path,
                                          subtitle=subtitle, lang=lang))

    if dump_json:
        path = os.path.join(outdir, "book.json")
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(
                {"title": book.title, "author": book.author, "lang": book.lang,
                 "blocks": [{"kind": b.kind, "html": b.html, "anchor": b.anchor}
                            for b in book.blocks],
                 "notes": [{"n": n.n, "html": n.html} for n in book.notes]},
                fh, ensure_ascii=False, indent=1)
        written.append(path)

    if not quiet:
        parts = sum(1 for b in book.blocks if b.kind == "part")
        print("книга: %s — %s" % (book.title, book.author or "автор не указан"))
        print("разделов: %d, частей: %d, абзацев: %d, примечаний: %d"
              % (sum(1 for b in book.blocks if b.kind == "chapter"), parts,
                 sum(1 for b in book.blocks if b.kind == "p"),
                 len(book.notes)))
        for path in written:
            print("записан файл: %s (%d байт)"
                  % (path, os.path.getsize(path)))
    return written


def main(argv=None) -> int:
    p = argparse.ArgumentParser(
        prog="build_ebook",
        description="Сборка электронной книги (HTML + EPUB3, ночная тема) "
                    "из PDF, HTML, EPUB, TXT или Markdown.",
        epilog="Примеры:\n"
               "  build_ebook.py книга.pdf --author \"Лев Толстой\"\n"
               "  build_ebook.py roman.txt --format html --subtitle \"Том 1\"\n"
               "  build_ebook.py book.epub -o build --theme day",
        formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("input", help="исходный файл: %s"
                   % ", ".join(sorted(FORMATS)))
    p.add_argument("-o", "--outdir", default=None,
                   help="куда складывать результат (по умолчанию — папка исходника)")
    p.add_argument("--title", default=None, help="название книги")
    p.add_argument("--author", default="", help="автор")
    p.add_argument("--subtitle", default="",
                   help="строка на обложке (напр. «Севастополь · 1855»)")
    p.add_argument("--lang", default="ru", help="язык (по умолчанию ru)")
    p.add_argument("--description", default=None,
                   help="meta description HTML-книги")
    p.add_argument("--format", choices=("html", "epub", "both"), default="both",
                   help="что собирать (по умолчанию оба варианта)")
    p.add_argument("--theme", choices=("night", "day"), default="night",
                   help="стартовая тема HTML-книги (по умолчанию night)")
    p.add_argument("--name", default=None,
                   help="имя выходных файлов (по умолчанию — название книги)")
    p.add_argument("--heading-mode", choices=("auto", "size", "bold", "isolate"),
                   default="auto",
                   help="как искать заголовки в PDF (по умолчанию auto)")
    p.add_argument("--footnotes", choices=("auto", "brackets", "none"),
                   default="auto",
                   help="как искать примечания в PDF (по умолчанию auto)")
    p.add_argument("--no-cover", action="store_true",
                   help="не рисовать обложку для EPUB")
    p.add_argument("--key", default="eb",
                   help="префикс localStorage в HTML (у каждой книги свой)")
    p.add_argument("--json", action="store_true",
                   help="сохранить промежуточный book.json")
    p.add_argument("--version", action="version",
                   version="build_ebook %s" % __version__)
    args = p.parse_args(argv)

    try:
        build(args.input, outdir=args.outdir, title=args.title,
              author=args.author, subtitle=args.subtitle, lang=args.lang,
              description=args.description, fmt=args.format,
              theme=args.theme, name=args.name,
              heading_mode=args.heading_mode, footnotes=args.footnotes,
              with_cover=not args.no_cover, key=args.key,
              dump_json=args.json)
    except (FileNotFoundError, ValueError, RuntimeError) as exc:
        print("ошибка: %s" % exc, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
