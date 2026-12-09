#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Build an unpublished install site from a fitted release, its course and SHA256SUMS."""

import argparse
import hashlib
from html import escape
import json
import os
from pathlib import Path
import re
import shutil
import struct
import sys
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
PORT = ROOT / "port"
STOCK = ROOT / "firmware"
sys.path[:0] = [str(ROOT / "tools"), str(PORT), str(STOCK / "tools")]
from fm1pkg_make import enc, crc16, KEY, FLASH_SIZE
from house_one import validate_song


def digest(data):
    return hashlib.sha256(data).hexdigest()


def verified(path, checksums):
    data = path.read_bytes()
    if checksums.get(path.name) != digest(data):
        raise ValueError(f"{path.name}: SHA-256 differs from the release checksum list")
    return data


def replace_one(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f"expected exactly one stock page marker {old[:72]!r}")
    return text.replace(old, new, 1)


def validate_firmware(pkg):
    if len(pkg) < 960:
        raise ValueError("firmware package is truncated")
    product = "".join(chr((v - i - 1) & 255) for i, v in enumerate(pkg[47:960:48]) if v != 125)
    if product != "FM-1_900":
        raise ValueError("unexpected fitted firmware identity")
    logical = b"".join(pkg[i:i + 47] for i in range(0, 960, 48)) + pkg[960:]
    header = bytearray(logical[:64])
    enc(header, 0, 64)
    file_crc, list_crc, size, count = struct.unpack_from("<HHIH", header)
    entries = logical[64:64 + 80 * count]
    if (size != len(logical) or count != 2 or crc16(header[2:]) != file_crc or
            header[16:22] != b"AC791N" or crc16(entries) != list_crc):
        raise ValueError("unexpected package header or damaged file list")
    for i, (kind, name) in enumerate(((0, b"flash.bin"), (100, b"ota.bin"))):
        entry = bytearray(entries[i * 80:(i + 1) * 80])
        enc(entry, 0, 80)
        typ, index, crc, _, start, length = struct.unpack_from("<HHHHII", entry)
        part = logical[start:start + length]
        if ((typ, index, entry[64:].split(b"\0", 1)[0]) != (kind, i, name) or not length or
                start < 64 + len(entries) or len(part) != length or crc16(part) != crc):
            raise ValueError(f"invalid package entry {name!r}")
        if kind == 0:
            area = bytearray(part[0x4000:0x4020])
            if len(part) != FLASH_SIZE or len(area) != 32:
                raise ValueError("unexpected stock flash bounds")
            enc(area, 0, 32, KEY)
            if struct.unpack_from("<H", area)[0] != crc16(area[2:]):
                raise ValueError("firmware does not use the stock package key")
        elif b"FELUCCA-LOADER-1" not in part:
            raise ValueError("stock update loader marker missing")
    return product


def lesson_count(image):
    if image[:16] != b"T2PK\x01sloop-2.8.5":
        raise ValueError("course uses a different fit")
    if image[32:36] == b"T2C4":
        from tater_course4 import parse_course
        lessons, song = parse_course(image)
    else:
        from pack_lesson import validate_fit_behavior
        from tater_course2 import parse_course
        lessons, song = parse_course(image, fit_behavior=validate_fit_behavior)
    validate_song(song)
    return len(lessons)


def load_catalog(assets, release_image):
    entries = json.loads((assets / "catalog.json").read_text())
    if not isinstance(entries, list) or not entries:
        raise ValueError("the lesson catalog needs a release entry")
    courses = []
    images = {}
    ids = set()
    for index, entry in enumerate(entries):
        course_id = entry["id"]
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", course_id) or course_id in ids:
            raise ValueError(f"invalid or repeated lesson catalog id: {course_id!r}")
        ids.add(course_id)
        if not all(isinstance(entry.get(k), str) and entry[k].strip() for k in ("title", "description")):
            raise ValueError(f"{course_id}: supply a title and description")
        author = entry.get("author", "")
        if not isinstance(author, str):
            raise ValueError(f"{course_id}: author must be a name")
        author = author.strip()
        author_url = entry.get("authorUrl")
        if author_url:
            url = urlsplit(author_url)
            if not author or url.scheme != "https" or not url.hostname:
                raise ValueError(f"{course_id}: authorUrl needs an author name and an HTTPS link")
        pack = entry["pack"]
        if index == 0:
            if pack != "release":
                raise ValueError("the first catalog entry must use the release pack")
            image = release_image
        else:
            if not re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9_.-]*\.tater", pack):
                raise ValueError(f"{course_id}: pack must name a .tater file in installer/packs")
            image = verified(assets / "packs" / pack, {pack: entry.get("sha256")})
        count = lesson_count(image)
        sha = digest(image)
        filename = f"lessons-{sha[:12]}.tater"
        if filename in images and images[filename] != image:
            raise ValueError(f"{course_id}: course filename checksum prefix collision")
        images[filename] = image
        courses.append(dict(id=course_id, title=entry["title"], author=author, authorUrl=author_url,
                            description=entry["description"], count=count,
                            course="../../firmware/" + filename, courseSHA=sha))
    return courses, images


def catalog_article(course):
    title_id = "catalog-" + course["id"]
    author = escape(course["author"])
    if course["authorUrl"]:
        author = f'<a href="{escape(course["authorUrl"])}">{author}</a>'
    count = course["count"]
    lessons = "1 lesson" if count == 1 else f"{count} lessons"
    metadata = f"By {author} · {lessons}" if author else lessons
    choice = "Choose this lesson" if count == 1 else "Choose this course"
    return f'''<article class="catalog-entry" aria-labelledby="{title_id}">
  <h3 id="{title_id}">{escape(course["title"])}</h3>
  <p class="catalog-meta">{metadata}</p>
  <p>{escape(course["description"])}</p>
  <a class="action" href="#tater-course" data-course-id="{course["id"]}" aria-describedby="{title_id}">{choice}</a>
</article>'''


def build(firmware, course, sums, output):
    # A separate empty destination prevents mixing candidates or publishing partial updates.
    if output.exists() and any(output.iterdir()):
        raise ValueError("choose an empty output folder for this site")
    checksums = {}
    for line in sums.read_text().splitlines():
        sha, filename = line.split(None, 1)
        checksums[filename.strip().lstrip("*")] = sha.lower()
    pkg, image = verified(firmware, checksums), verified(course, checksums)
    product = validate_firmware(pkg)
    stock_docs, assets = STOCK / "docs", PORT / "installer"
    courses, images = load_catalog(assets, image)
    default_course = courses[0]
    app = output / "webapp"
    shutil.copytree(stock_docs / "webapp", app)
    licenses = output / "licenses"
    shutil.copytree(sums.parent / "LICENSES", licenses / "LICENSES")
    for name in ("LICENSE", "LICENSING.md"):
        shutil.copyfile(sums.parent / name, licenses / name)
    files = output / "firmware"
    files.mkdir()
    fw_name = "tater-" + digest(pkg)[:12] + ".fwsc"
    sums_text = []
    for name, data in [(fw_name, pkg), *images.items()]:
        (files / name).write_bytes(data)
        sums_text.append(f"{digest(data)}  {name}\n")
    (files / "SHA256SUMS").write_text("".join(sums_text))
    page = app / "installer/index.html"
    html = page.read_text()
    meta = re.search(r"(?m)^const meta = (\{.*\});$", html)
    if not meta or json.loads(meta[1]).get("product") != product:
        raise ValueError("upstream installer metadata changed")
    manifest = json.loads(meta[1])
    manifest.update(pkg="../../firmware/" + fw_name, sha256=digest(pkg))
    html = replace_one(html, meta[0], "const meta = " + json.dumps(manifest) + ";")
    html = replace_one(html, "<title>SLOOP installer</title>", "<title>Install TATER for SLOOP 2.8.5</title>")
    html = replace_one(html, '<link rel="icon" href="../icon-192.png">',
                       '<link rel="icon" type="image/png" sizes="64x64" href="tater-icon.png">')
    panel = (assets / "panel.html").read_text().replace("__COUNT__", str(default_course["count"]))
    panel = replace_one(panel, "__COURSE_CATALOG__", "\n".join(catalog_article(c) for c in courses))
    lesson_panel = (assets / "lessons.html").read_text()
    commit = os.environ.get("GITHUB_SHA", "")
    if re.fullmatch("[0-9a-f]{40}", commit):
        source = 'href="https://github.com/davydegravy/tater-sloop2"'
        lesson_panel = replace_one(lesson_panel, source, source[:-1] + f'/tree/{commit}"')
    # Keep the original updater and service worker. Supply TATER's own interface for them.
    for tag, replacement in (
        ("style", '<link rel="stylesheet" href="installer.css">'),
        ("main", "<main>\n" + panel + lesson_panel + "</main>"),
    ):
        sections = re.findall(fr"<{tag}>.*?</{tag}>", html, re.DOTALL)
        if len(sections) != 1:
            raise ValueError(f"expected exactly one upstream {tag} element")
        html = replace_one(html, sections[0], replacement)
    html = replace_one(html, 'name="theme-color" content="#000000"', 'name="theme-color" content="#ffcba4"')
    html = replace_one(html, 'document.documentElement.lang = lang;', '$("status").lang = lang;')
    html = replace_one(html, 'say(`SLOOP ${meta.version}`);', 'say(`TATER for SLOOP ${meta.version}`);')
    spec = dict(firmware=manifest["pkg"], firmwareSHA=digest(pkg), course=default_course["course"],
                courseSHA=default_course["courseSHA"], flashBytes=FLASH_SIZE, key=KEY,
                courses=[{k: c[k] for k in ("id", "title", "author", "count", "course", "courseSHA")} for c in courses])
    # Catalogue text is data even when an author includes HTML in a title.
    spec_json = json.dumps(spec).replace("<", "\\u003c")
    bridge = ('\nimport {attachTater} from "./page.js";\n'
              'attachTater({Link, pack7, unpack7, parseRequest, response, UPGRADE, logicalImage, '
              'sha256hex, busy: () => writing, lock: lockAll}, ' + spec_json + ');\n')
    html = replace_one(html, "\n</script>", bridge + "</script>")
    for credit in ("SLOOP 2.8.5 by isod89", "Leo Kuroshita", "Hügelton Instruments", "Hügelton Sample Pack"):
        if credit not in html:
            raise ValueError(f"required upstream credit missing: {credit}")
    page.write_text(html)
    installer_files = ["boot.js", "course.js", "page.js", "installer.css", "tater.png", "tater-icon.png", "lesson-sans.woff"]
    for name in installer_files:
        shutil.copy(assets / name, app / "installer" / name)
    (app / "installer/screens").mkdir()
    screenshots = {
        "melody": "hello/host-step-14.png",
        "drums": "sixteen-boxes/four-kicks.png",
        "notes": "note-dial/stock-after.png",
        "effects": "computer-course/hint.png",
    }
    for name, capture in screenshots.items():
        image_path = f"screens/{name}.png"
        shutil.copyfile(PORT / "evidence" / capture, app / "installer" / image_path)
        installer_files.append(image_path)
    root = (stock_docs / "index.html").read_text().replace("SLOOP", "TATER for SLOOP 2.8.5")
    (output / "index.html").write_text(root)
    # Preserve the stock offline editor and its network-first service worker. Its cache
    # also receives the versioned firmware and every listed pack, with an isolated prefix.
    sw_path = app / "sw.js"
    worker = sw_path.read_text().replace('"sloop-site-"', '"tater-sloop2-site-"')
    files_line = re.search(r"(?m)^const FILES = (\[.*?\]);", worker)
    if not files_line:
        raise ValueError("upstream offline file list changed")
    offline = [f for f in json.loads(files_line[1]) if not f.endswith(".fwsc")]
    offline += ["../firmware/" + name for name in (fw_name, *images, "SHA256SUMS")]
    offline += ["installer/" + name for name in installer_files]
    stamp = hashlib.sha256()
    for url in sorted(offline):
        p = app / url
        stamp.update(url.encode() + b"\0" + (p / "index.html" if p.is_dir() else p).read_bytes())
    worker = replace_one(worker, files_line[0], "const FILES = " + json.dumps(offline) + ";")
    worker, changed = re.subn(r'(?m)^const STAMP = "[^"]+";', f'const STAMP = "{stamp.hexdigest()[:20]}";', worker)
    if changed != 1:
        raise ValueError("upstream offline cache stamp changed")
    sw_path.write_text(worker)
    print(f"{page}: {len(courses)} catalog entries, firmware {digest(pkg)}, default course {default_course['courseSHA']}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("firmware", "course", "checksums", "output"):
        p.add_argument(name, type=Path)
    a = p.parse_args()
    build(a.firmware, a.course, a.checksums, a.output)
