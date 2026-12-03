#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Точка входа: python build_ebook.py книга.pdf [параметры]"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ebook.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
