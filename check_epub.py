# -*- coding: utf-8 -*-
"""Проверка собранного EPUB: структура, XML, внутренние ссылки, примечания."""
import re
import sys
import zipfile
from xml.etree import ElementTree as ET

path = sys.argv[1] if len(sys.argv) > 1 else "Севастопольские рассказы.epub"
zf = zipfile.ZipFile(path)
names = zf.namelist()
errors = []

# 1. mimetype первым и без сжатия
if names[0] != "mimetype":
    errors.append("первый файл архива: %s" % names[0])
info = zf.getinfo("mimetype")
if info.compress_type != zipfile.ZIP_STORED:
    errors.append("mimetype сжат")
if zf.read("mimetype") != b"application/epub+zip":
    errors.append("содержимое mimetype")

# 2. контейнер
container = ET.fromstring(zf.read("META-INF/container.xml"))
opf_path = None
for el in container.iter():
    if el.tag.endswith("rootfile"):
        opf_path = el.get("full-path")
if not opf_path:
    errors.append("нет rootfile")
    opf_path = "OEBPS/content.opf"

# 3. пакет
opf = ET.fromstring(zf.read(opf_path))
NS = {"opf": "http://www.idpf.org/2007/opf"}
manifest = {}
for it in opf.findall(".//opf:manifest/opf:item", NS):
    manifest[it.get("id")] = (it.get("href"), it.get("properties", ""))
spine = [el.get("idref") for el in opf.findall(".//opf:spine/opf:itemref", NS)]
for rid in spine:
    if rid not in manifest:
        errors.append("spine ссылается на несуществующий id %s" % rid)
nav = [i for i, (h, p) in manifest.items() if "nav" in p]
if not nav:
    errors.append("нет nav-документа (properties=nav)")
cover_items = [i for i, (h, p) in manifest.items() if "cover-image" in p]
if not cover_items:
    errors.append("нет обложки (properties=cover-image)")

base = opf_path.rsplit("/", 1)[0]

# 4. XML каждого документа манифеста
docs = {}
for rid, (href, _) in manifest.items():
    full = "%s/%s" % (base, href)
    if full not in names:
        errors.append("в манифесте есть, в архиве нет: %s" % full)
        continue
    data = zf.read(full)
    if href.endswith((".xhtml", ".xml", ".ncx", ".opf")):
        try:
            docs[full] = ET.fromstring(data)
        except ET.ParseError as exc:
            errors.append("XML сломан в %s: %s" % (full, exc))
    elif href.endswith(".css"):
        pass

# 5. внутренние ссылки
id_re = re.compile(r'^.*\.x?html?#(.+)$')
href_re = re.compile(r'(?:href|src)="([^"]+)"')
problems = 0
for full, root in docs.items():
    ids = {el.get("id") for el in root.iter() if el.get("id")}
    for el in root.iter():
        for attr in ("href", "src"):
            v = el.get(attr)
            if not v or v.startswith(("http:", "https:", "mailto:")):
                continue
            if "#" in v:
                file_part, frag = v.split("#", 1)
            else:
                file_part, frag = v, None
            if file_part:
                target = ("%s/%s" % (base, file_part)) if not file_part.startswith("/") \
                    else file_part.lstrip("/")
                target = target.replace("\\", "/")
            else:
                target = full
            if target not in names:
                errors.append("битая ссылка %s -> %s (из %s)" % (v, target, full))
                problems += 1
                continue
            if frag and target.endswith((".xhtml", ".html", ".xht")):
                troot = docs.get(target)
                if troot is not None:
                    tids = {e.get("id") for e in troot.iter() if e.get("id")}
                    if frag not in tids:
                        errors.append("нет якоря #%s в %s" % (frag, target))
                        problems += 1

# 6. примечания: количество ссылок и сносок
notes_doc = None
for full in docs:
    if full.endswith("notes.xhtml"):
        notes_doc = full
if notes_doc:
    nroot = docs[notes_doc]
    fn_ids = [e.get("id") for e in nroot.iter()
              if e.get("id") and re.match(r"fn-\d+$", e.get("id"))]
    refs = set()
    for full, root in docs.items():
        if full == notes_doc:
            continue
        for e in root.iter():
            for attr in ("href", "id"):
                v = e.get(attr) or ""
                m = re.search(r"fnref-(\d+)$", v) or re.search(r"#fn-(\d+)$", v)
                if m:
                    refs.add(int(m.group(1)))
    print("примечаний в notes.xhtml: %d, ссылок в тексте: %d"
          % (len(fn_ids), len(refs)))
else:
    print("notes.xhtml отсутствует")

# 7. содержимое spine-документов непустое
for rid in spine:
    href = manifest[rid][0]
    full = "%s/%s" % (base, href)
    root = docs.get(full)
    if root is not None:
        text = "".join(root.itertext()).strip()
        if not text:
            errors.append("пустой документ в spine: %s" % full)

if errors:
    print("ОШИБКИ (%d):" % len(errors))
    for e in errors[:40]:
        print(" -", e)
    sys.exit(1)
print("EPUB OK: %d файлов, spine=%d" % (len(names), len(spine)))
