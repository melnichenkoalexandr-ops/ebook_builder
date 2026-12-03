# -*- coding: utf-8 -*-
"""Выбор извлекателья по расширению файла."""
from __future__ import annotations

import os
from typing import Optional

from .model import Book

FORMATS = {
    ".pdf": ("ebook.extract_pdf", "PDF"),
    ".html": ("ebook.extract_markup", "HTML"),
    ".htm": ("ebook.extract_markup", "HTML"),
    ".xhtml": ("ebook.extract_markup", "XHTML"),
    ".epub": ("ebook.extract_markup", "EPUB"),
    ".txt": ("ebook.extract_text", "текст"),
    ".text": ("ebook.extract_text", "текст"),
    ".md": ("ebook.extract_text", "Markdown"),
    ".markdown": ("ebook.extract_text", "Markdown"),
}


def extract(path: str, *, title: Optional[str] = None, author: str = "",
            lang: str = "ru", **kwargs) -> Book:
    """Читает книгу из PDF/HTML/EPUB/TXT и возвращает модель Book."""
    if not os.path.exists(path):
        raise FileNotFoundError(path)
    ext = os.path.splitext(path)[1].lower()
    if ext not in FORMATS:
        raise ValueError(
            "неподдерживаемый формат «%s» — нужны %s"
            % (ext or "(нет расширения)", ", ".join(sorted(FORMATS))))
    module_name, _ = FORMATS[ext]
    module = __import__(module_name, fromlist=["extract"])
    return module.extract(path, title=title, author=author, lang=lang, **kwargs)
