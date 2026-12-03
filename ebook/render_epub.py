# -*- coding: utf-8 -*-
"""Сборка EPUB3 с ночной темой из модели книги."""
from __future__ import annotations

import datetime
import os
import re
import uuid
import zipfile
from typing import List, Optional

from . import theme
from .layout import group_stories, strip_tags
from .model import Book, esc

FN_TOKEN_RE = re.compile(r"\[\[fn:(\d+)\]\]")

XHTML = ('<?xml version="1.0" encoding="utf-8"?>\n<!DOCTYPE html>\n'
         '<html xmlns="http://www.w3.org/1999/xhtml" '
         'xmlns:epub="http://www.idpf.org/2007/ops" '
         'lang="%(lang)s" xml:lang="%(lang)s">\n'
         '<head>\n<meta charset="utf-8"/>\n<title>%(title)s</title>\n'
         '<link rel="stylesheet" type="text/css" href="style.css"/>\n</head>\n'
         '<body>%(body)s</body>\n</html>\n')


def _doc(title: str, body: str, lang: str = "ru") -> str:
    return XHTML % {"lang": esc(lang), "title": esc(title), "body": body}


# ------------------------------------------------------------------ оформление
EPUB_CSS = r"""
:root{
  color-scheme:dark;
  --bg:#0c0b09; --panel:#14120e; --panel-2:#1a1712;
  --ink:#d5cdbd; --ink-strong:#f1eadb; --muted:#978d7a; --faint:#736a59;
  --gold:#c9a86a; --gold-soft:#9a7c4b;
  --line:rgba(201,168,106,.18); --line-soft:rgba(255,255,255,.06);
  --serif:"Palatino Linotype","Book Antiqua",Palatino,Georgia,"Times New Roman",serif;
  --sans:"Segoe UI",system-ui,-apple-system,Arial,sans-serif;
}
@media (prefers-color-scheme: light){
  :root{
    color-scheme:light;
    --bg:#f4efe4; --panel:#fbf7ee; --panel-2:#fffdf7;
    --ink:#332d24; --ink-strong:#1d1812; --muted:#6b6152; --faint:#8d8272;
    --gold:#8a682e; --gold-soft:#a8874b;
    --line:rgba(120,92,44,.22); --line-soft:rgba(0,0,0,.07);
  }
}
body{
  margin:0; padding:1em 1.1em;
  background:var(--bg); color:var(--ink);
  font-family:var(--serif); font-size:1em; line-height:1.72;
}
h1{
  font-weight:400; font-size:1.7em; line-height:1.2;
  color:var(--ink-strong); text-align:center;
  margin:1.4em 0 1em;
}
h2.part{
  display:flex; align-items:center; gap:1.1rem;
  font-weight:400; font-size:.8em; letter-spacing:.16em;
  color:var(--gold-soft); text-align:center;
  margin:2.4em 0 1.4em;
}
h2.part::before,h2.part::after{
  content:""; flex:1; height:1px;
  background:linear-gradient(90deg,transparent,var(--line));
}
h2.part::after{background:linear-gradient(270deg,transparent,var(--line))}
h2.part span{font-family:var(--sans)}
p{margin:0; text-indent:1.45em; text-align:left}
p.first,p.dialog{text-indent:0}
p.dialog + p.dialog{margin-top:.15em}
p.opening{text-indent:0}
p.opening::first-letter{
  float:left; font-size:3.4em; line-height:.78;
  padding:.06em .13em 0 0; color:var(--gold); font-weight:400;
}
em,i{font-style:italic}
.sep{
  display:flex; justify-content:center; align-items:center;
  gap:1rem; margin:2.2em 0; text-indent:0;
}
.sep::before,.sep::after{
  content:""; width:2.6rem; height:1px;
  background:linear-gradient(90deg,transparent,var(--line));
}
.sep::after{background:linear-gradient(270deg,transparent,var(--line))}
.diamond{
  width:6px; height:6px; flex:none; transform:rotate(45deg);
  background:var(--gold-soft);
}
.datelines{margin:2.4em 0 0; text-align:center}
.datelines p{
  margin:0; text-indent:0; text-align:center;
  font-family:var(--sans); font-size:.7em; letter-spacing:.24em;
  text-transform:uppercase; color:var(--faint); line-height:2;
}
sup.fn{font-size:.6em; line-height:0; vertical-align:super}
sup.fn a{color:var(--gold); text-decoration:none}
.notes-list{list-style:none; margin:1em 0; padding:0}
.notes-list li{
  position:relative; padding-left:2.6rem;
  margin:0 0 1.1rem; font-size:.92em; line-height:1.62; color:var(--muted);
}
.note-n{
  position:absolute; left:0; top:.05em;
  font-family:var(--sans); font-size:.72em; letter-spacing:.06em;
  color:var(--gold-soft);
}
.note-text em{color:var(--ink)}
.note-back{color:var(--gold-soft); text-decoration:none}
.cover-page{margin:0; padding:0; text-align:center}
.cover-page img{max-width:100%; height:auto}
.titlepage{padding-top:25%; text-align:center}
.titlepage .t-author{
  font-family:var(--sans); font-size:.8em; letter-spacing:.4em;
  text-transform:uppercase; color:var(--gold);
}
.titlepage h1{font-size:2.4em; margin:.4em 0}
.titlepage .t-sub{
  font-family:var(--sans); font-size:.75em; letter-spacing:.3em;
  text-transform:uppercase; color:var(--muted);
}
"""


# ------------------------------------------------------------------ части
def _items_html(items, detok) -> str:
    buf = []
    i = 0
    while i < len(items):
        kind, val = items[i]
        if kind == "sep":
            buf.append('<div class="sep" aria-hidden="true"><span class="diamond"></span></div>')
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


def render(book: Book, outdir: str, *, name: Optional[str] = None,
           cover_path: Optional[str] = None, subtitle: str = "",
           lang: Optional[str] = None) -> str:
    """Собирает .epub и возвращает путь к файлу."""
    lang = lang or book.lang
    stories = group_stories(book)
    name = name or book.title or "book"
    out_path = os.path.join(outdir, name + ".epub")

    seen: set = set()
    fn_file: dict = {}
    current = {"file": ""}

    def detok(s: str) -> str:
        def repl(m):
            n = m.group(1)
            attrs = ' href="notes.xhtml#fn-%s"' % n
            if n not in seen:
                seen.add(n)
                attrs += ' id="fnref-%s"' % n
                fn_file[n] = current["file"]
            return '<sup class="fn"><a%s>%s</a></sup>' % (attrs, n)
        return FN_TOKEN_RE.sub(repl, s)

    # --- главы
    chapters: List[dict] = []
    for i, st in enumerate(stories, 1):
        current["file"] = "ch%d.xhtml" % i
        body = ['<h1 id="%s">%s</h1>' % (st["anchor"], esc(st["title"]))]
        for part in st["parts"]:
            if part["num"] is not None and part["anchor"]:
                body.append('<h2 class="part" id="%s"><span>%d</span></h2>'
                            % (part["anchor"], part["num"]))
            body.append(_items_html(part["items"], detok))
        chapters.append({"file": current["file"], "id": st["anchor"],
                         "title": st["title"],
                         "parts": [p for p in st["parts"]
                                   if p["num"] is not None and p["anchor"]],
                         "body": "\n".join(body)})

    # --- примечания
    notes_body = ["<h1>Примечания</h1>", '<ol class="notes-list">']
    first_file = chapters[0]["file"] if chapters else "notes.xhtml"
    for note in book.notes:
        back = ""
        if note.n in seen:
            back = ' <a class="note-back" href="%s#fnref-%d">↩</a>' % (
                fn_file.get(note.n, first_file), note.n)
        notes_body.append(
            '<li id="fn-%d"><span class="note-n">%d</span>'
            '<div class="note-text">%s%s</div></li>'
            % (note.n, note.n, note.html, back))
    notes_body.append("</ol>")
    notes_doc = _doc("Примечания", "\n".join(notes_body), lang)

    # --- обложка / титул
    if cover_path and os.path.exists(cover_path):
        cover_body = ('<div class="cover-page"><img src="cover.jpg" alt="%s"/></div>'
                      % esc(book.title))
    else:
        cover_body = ('<div class="titlepage">'
                      '<p class="t-author">%s</p><h1>%s</h1><p class="t-sub">%s</p>'
                      '</div>' % (esc(book.author), esc(book.title), esc(subtitle)))
    cover_doc = _doc(book.title, cover_body, lang)

    # --- навигация EPUB3
    nav_items = []
    for i, ch in enumerate(chapters, 1):
        li = ['<li><a href="%s#%s">%s</a>' % (ch["file"], ch["id"], esc(ch["title"]))]
        if ch["parts"]:
            li.append("<ol>")
            for p in ch["parts"]:
                li.append('<li><a href="%s#%s">%d</a></li>'
                          % (ch["file"], p["anchor"], p["num"]))
            li.append("</ol>")
        li.append("</li>")
        nav_items.append("".join(li))
    nav_doc = (
        '<?xml version="1.0" encoding="utf-8"?>\n<!DOCTYPE html>\n'
        '<html xmlns="http://www.w3.org/1999/xhtml" '
        'xmlns:epub="http://www.idpf.org/2007/ops" lang="%s" xml:lang="%s">\n'
        '<head><meta charset="utf-8"/><title>Содержание</title></head>\n'
        '<body>\n<nav epub:type="toc" id="toc"><h1>Содержание</h1>\n<ol>\n%s\n</ol>\n</nav>\n'
        '<nav epub:type="landmarks" hidden="hidden">\n<ol>\n'
        '<li><a epub:type="cover" href="cover.xhtml">Обложка</a></li>\n'
        '<li><a epub:type="bodymatter" href="%s">Начало</a></li>\n'
        '</ol>\n</nav>\n</body>\n</html>\n'
        % (esc(lang), esc(lang), "\n".join(nav_items),
           chapters[0]["file"] if chapters else "notes.xhtml"))

    # --- NCX (совместимость со старыми читалками)
    ncx_points = []
    order = 0
    for ch in chapters:
        order += 1
        kids = ""
        if ch["parts"]:
            inner = []
            for p in ch["parts"]:
                order += 1
                inner.append(
                    '<navPoint id="np-%d" playOrder="%d"><navLabel><text>%d</text></navLabel>'
                    '<content src="%s#%s"/></navPoint>'
                    % (order, order, p["num"], ch["file"], p["anchor"]))
            kids = "".join(inner)
        ncx_points.append(
            '<navPoint id="np-%d" playOrder="%d"><navLabel><text>%s</text></navLabel>'
            '<content src="%s#%s"/>%s</navPoint>'
            % (order, order, esc(ch["title"]), ch["file"], ch["id"], kids))
    if book.notes:
        order += 1
        ncx_points.append(
            '<navPoint id="np-%d" playOrder="%d"><navLabel><text>Примечания</text></navLabel>'
            '<content src="notes.xhtml"/></navPoint>' % (order, order))
    uid = "urn:uuid:%s" % uuid.uuid5(uuid.NAMESPACE_URL,
                                     "urn:eb:%s/%s" % (book.title, book.author))
    ncx_doc = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1">\n'
        '<head><meta name="dtb:uid" content="%s"/>'
        '<meta name="dtb:depth" content="2"/>'
        '<meta name="dtb:totalPageCount" content="0"/>'
        '<meta name="dtb:maxPageNumber" content="0"/></head>\n'
        '<docTitle><text>%s</text></docTitle>\n<navMap>\n%s\n</navMap>\n</ncx>\n'
        % (uid, esc(book.title), "\n".join(ncx_points)))

    # --- package.opf
    modified = datetime.datetime.now(datetime.timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%SZ")
    manifest = [
        '<item id="nav" href="nav.xhtml" properties="nav"/>',
        '<item id="css" href="style.css" media-type="text/css"/>',
        '<item id="cover-x" href="cover.xhtml" media-type="application/xhtml+xml"/>',
        '<item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/>',
    ]
    if cover_path and os.path.exists(cover_path):
        manifest.append('<item id="cover-img" href="cover.jpg" '
                        'media-type="image/jpeg" properties="cover-image"/>')
    for i, ch in enumerate(chapters, 1):
        manifest.append('<item id="ch%d" href="%s" media-type="application/xhtml+xml"/>'
                        % (i, ch["file"]))
    if book.notes:
        manifest.append('<item id="notes" href="notes.xhtml" '
                        'media-type="application/xhtml+xml"/>')

    spine = ['<itemref idref="cover-x"/>']
    for i in range(1, len(chapters) + 1):
        spine.append('<itemref idref="ch%d"/>' % i)
    if book.notes:
        spine.append('<itemref idref="notes"/>')

    opf = ('<?xml version="1.0" encoding="utf-8"?>\n'
           '<package xmlns="http://www.idpf.org/2007/opf" version="3.0" '
           'unique-identifier="uid" xml:lang="%s">\n'
           '<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">\n'
           '<dc:identifier id="uid">%s</dc:identifier>\n'
           '<dc:title>%s</dc:title>\n'
           '<dc:creator>%s</dc:creator>\n'
           '<dc:language>%s</dc:language>\n'
           '<meta property="dcterms:modified">%s</meta>\n'
           '<meta name="cover" content="cover-img"/>\n'
           '</metadata>\n<manifest>\n%s\n</manifest>\n<spine toc="ncx">\n%s\n</spine>\n'
           '</package>\n'
           % (esc(lang), uid, esc(book.title), esc(book.author), esc(lang),
              modified, "\n".join(manifest), "\n".join(spine)))

    container = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<container version="1.0" '
        'xmlns="urn:oasis:names:tc:opendocument:xmlns:container">\n'
        '<rootfiles>\n'
        '<rootfile full-path="OEBPS/content.opf" '
        'media-type="application/oebps-package+xml"/>\n'
        '</rootfiles>\n</container>\n')

    # --- запись архива (mimetype первым и без сжатия)
    os.makedirs(outdir, exist_ok=True)
    with zipfile.ZipFile(out_path, "w") as zf:
        zf.writestr(zipfile.ZipInfo("mimetype"), "application/epub+zip",
                    zipfile.ZIP_STORED)
        zf.writestr("META-INF/container.xml", container,
                    zipfile.ZIP_DEFLATED)
        zf.writestr("OEBPS/content.opf", opf, zipfile.ZIP_DEFLATED)
        zf.writestr("OEBPS/nav.xhtml", nav_doc, zipfile.ZIP_DEFLATED)
        zf.writestr("OEBPS/toc.ncx", ncx_doc, zipfile.ZIP_DEFLATED)
        zf.writestr("OEBPS/style.css", EPUB_CSS, zipfile.ZIP_DEFLATED)
        zf.writestr("OEBPS/cover.xhtml", cover_doc, zipfile.ZIP_DEFLATED)
        if cover_path and os.path.exists(cover_path):
            with open(cover_path, "rb") as fh:
                zf.writestr("OEBPS/cover.jpg", fh.read(), zipfile.ZIP_DEFLATED)
        for ch in chapters:
            zf.writestr("OEBPS/%s" % ch["file"],
                        _doc(ch["title"], ch["body"], lang),
                        zipfile.ZIP_DEFLATED)
        if book.notes:
            zf.writestr("OEBPS/notes.xhtml", notes_doc, zipfile.ZIP_DEFLATED)

    return out_path
