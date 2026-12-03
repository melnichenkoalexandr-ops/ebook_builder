# -*- coding: utf-8 -*-
"""Универсальный сборщик электронных книг (HTML + EPUB3, ночная тема)."""
__version__ = "1.0.0"

from .model import Book, Block, Note, FN_TOKEN  # noqa: F401
from .extract import extract  # noqa: F401
