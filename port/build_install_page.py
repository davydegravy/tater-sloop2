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
# The manual download must match the exact bytes used by the web installer.
RELEASE_SHA256 = "f290b1121f042825d2777762942ffc08c6d4326989db5f0da5ca714e01cf4963"
RELEASE_URL = ("https://github.com/davydegravy/tater-sloop2/releases/download/"
               "tater-sloop-2.8.5/tater-sloop-2.8.5.fwsc")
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
    if len(image)<16 or image[:4]!=b"T2PK" or image[5:16]!=b"sloop-2.8.5" or image[4] not in (1,2,3):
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


def load_catalog(assets, release_image, *, release_path=None):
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
        language = entry.get("language", "")
        if not isinstance(language, str):
            raise ValueError(f"{course_id}: language must be text")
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
            path = release_path
        else:
            if not re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9_.-]*\.tater", pack):
                raise ValueError(f"{course_id}: pack must name a .tater file in installer/packs")
            path = assets / "packs" / pack
            image = verified(path, {pack: entry.get("sha256")})
        count = lesson_count(image)
        credits = []
        if path and path.with_suffix(".credits.json").exists():
            from tater_credits import read_credits
            credits = read_credits(path.with_suffix(".credits.json"), count)
        origin = entry.get("origin", "")
        if not isinstance(origin, str):
            raise ValueError(f"{course_id}: origin must be text")
        series = entry.get("series", "")
        if not isinstance(series, str):
            raise ValueError(f"{course_id}: series must be text")
        size = f'{count} {"lesson" if count == 1 else "lessons"}'
        details = " · ".join(filter(None, (size, language.strip())))
        label = f'{entry["title"]} · {details}'
        if series.strip():
            label += f" ({series.strip()})"
        parts = entry.get("parts", [])
        if not isinstance(parts, list) or not all(
            isinstance(part, dict) and type(part.get("lessons")) is int and part["lessons"] > 0
            and all(isinstance(part.get(k), str) and part[k].strip() for k in ("title", "description"))
            for part in parts
        ):
            raise ValueError(f"{course_id}: each part needs a title, description and positive lesson count")
        if parts and sum(part["lessons"] for part in parts) != count:
            raise ValueError(f"{course_id}: the parts must cover the lessons in the pack")
        sha = digest(image)
        filename = f"lessons-{sha[:12]}.tater"
        if filename in images and images[filename] != image:
            raise ValueError(f"{course_id}: course filename checksum prefix collision")
        images[filename] = image
        courses.append(dict(id=course_id, title=entry["title"], author=author, authorUrl=author_url,
                            description=entry["description"], count=count, label=label, details=details, parts=parts,
                            credits=credits, origin=origin,
                            course="../../firmware/" + filename, courseSHA=sha))
    return courses, images


def course_outline(course, *, selectable=False, hidden=False):
    if not course["parts"]:
        return ""
    attrs = f' data-parts-for="{course["id"]}"' if selectable else ""
    items, start = [], 1
    for part in course["parts"]:
        end = start + part["lessons"] - 1
        span = f"lessons {start}–{end}" if end > start else f"lesson {start}"
        items.append(f'<li><strong>{escape(part["title"])}</strong> <small>({span})</small>'
                     f'<span>{escape(part["description"])}</span></li>')
        start = end + 1
    return (f'<ol class="course-parts" aria-label="Course outline"{attrs}{" hidden" if hidden else ""}>'
            + "".join(items) + "</ol>")


def pack_choice(course, *, checked):
    byline = f'<span>By {escape(course["author"])}</span>' if course["author"] else ""
    return f'''<label class="pack-choice">
    <input type="radio" name="pack" value="{course["id"]}"{" checked" if checked else ""}>
    <span class="pack-name"><strong>{escape(course["title"])}</strong>{byline}</span>
    <span class="pack-details">{escape(course["details"])}</span>
  </label>'''


def catalog_article(course):
    title_id = "catalog-" + course["id"]
    author = escape(course["author"])
    if course["authorUrl"]:
        author = f'<a href="{escape(course["authorUrl"])}">{author}</a>'
    byline = f'<p class="catalog-meta">By {author}</p>' if author else ""
    outline = course_outline(course)
    if outline:
        outline = f'<details><summary>Course outline</summary>{outline}</details>'
    return f'''<article class="catalog-entry" aria-labelledby="{title_id}">
  <p class="pack-details">{escape(course["details"])}</p>
  <h3 id="{title_id}">{escape(course["title"])}</h3>{byline}
  <p>{escape(course["description"])}</p>
  <div class="pack-actions">
    <a class="action" href="?pack={course["id"]}#tater-course" data-course-id="{course["id"]}" aria-describedby="{title_id}">Choose pack</a>
    <a class="course-credits" href="credits.html#credits-{course["id"]}" aria-describedby="{title_id}">Lesson credits</a>
  </div>{outline}
</article>'''


def credits_section(course):
    authors = list(course["credits"])
    byline = course["author"]
    if byline and not any(credit["name"] == byline for credit in authors):
        authors.insert(0, dict(name=byline, about="", lessons=[], videos=[], channel=""))
    cards = []
    for credit in authors:
        name = escape(credit["name"])
        if credit["name"] == byline and course["authorUrl"]:
            name = f'<a href="{escape(course["authorUrl"])}">{name}</a>'
        lessons = credit["lessons"]
        if lessons:
            scope = ("Lesson " if len(lessons) == 1 else "Lessons ") + ", ".join(map(str, lessons))
        else:
            scope = "Lesson 1" if course["count"] == 1 else f'All {course["count"]} lessons'
        about = f'<p>{escape(credit["about"])}</p>' if credit["about"] else ""
        links = []
        if credit["channel"]:
            links.append(f'<a class="author-channel" href="{escape(credit["channel"])}">YouTube channel</a>')
        for video in credit["videos"]:
            links.append(f'<a class="author-video" href="{escape(video["url"])}">{escape(video["title"])}</a>')
        videos = ('<ul class="author-links">' + "".join(f"<li>{link}</li>" for link in links) + '</ul>') if links else ""
        cards.append(f'<article class="author-credit"><h3>{name}</h3>'
                     f'<p class="credit-scope">{scope}</p>{about}{videos}</article>')
    context = course["origin"] or course["description"]
    return (f'<section class="credits-course" id="credits-{course["id"]}">'
            f'<h2>{escape(course["label"])}</h2><p>{escape(context)}</p>' + "".join(cards) +
            f'<p><a href="./?pack={course["id"]}#tater-course">Choose this pack</a></p></section>')


def build(firmware, course, sums, output):
    # A separate empty destination prevents mixing candidates or publishing partial updates.
    if output.exists() and any(output.iterdir()):
        raise ValueError("choose an empty output folder for this site")
    checksums = {}
    for line in sums.read_text().splitlines():
        sha, filename = line.split(None, 1)
        checksums[filename.strip().lstrip("*")] = sha.lower()
    pkg, image = verified(firmware, checksums), verified(course, checksums)
    validate_firmware(pkg)
    stock_docs, assets = STOCK / "docs", PORT / "installer"
    courses, images = load_catalog(assets, image, release_path=course)
    default_course = courses[0]
    app = output / "webapp"
    # The editor retains its stock assets. Only TATER's installer is published.
    shutil.copytree(stock_docs / "webapp", app,
                    ignore=lambda folder, names: {"installer"} if Path(folder) == stock_docs / "webapp" else set())
    (app / "installer").mkdir()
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
    body = (assets / "panel.html").read_text() + "\n" + (assets / "lessons.html").read_text()
    body = replace_one(body, "__FIRMWARE_DOWNLOAD__", "../../firmware/" + fw_name)
    mirror = (f' · <a id="firmware-mirror" href="{RELEASE_URL}" download rel="noreferrer">GitHub mirror</a>'
              if digest(pkg) == RELEASE_SHA256 else "")
    body = replace_one(body, "__FIRMWARE_MIRROR__", mirror)
    body = replace_one(body, "__COURSE_CATALOG__", "\n".join(catalog_article(c) for c in courses))
    body = replace_one(body, "__PACK_CHOICES__", "\n".join(
        pack_choice(c, checked=(i == 0)) for i, c in enumerate(courses)))
    body = replace_one(body, "__SELECTED_DESCRIPTION__", escape(default_course["description"]))
    body = replace_one(body, "__SELECTED_CREDITS__", f'credits.html#credits-{default_course["id"]}')
    body = replace_one(body, "__COURSE_OUTLINES__", "\n".join(
        course_outline(c, selectable=True, hidden=(i != 0)) for i, c in enumerate(courses)))
    commit = os.environ.get("GITHUB_SHA", "")
    if re.fullmatch("[0-9a-f]{40}", commit):
        source = 'href="https://github.com/davydegravy/tater-sloop2"'
        body = replace_one(body, source, source[:-1] + f'/tree/{commit}"')
    spec = dict(firmware="../../firmware/" + fw_name, firmwareSHA=digest(pkg), course=default_course["course"],
                courseSHA=default_course["courseSHA"], flashBytes=FLASH_SIZE, key=KEY,
                courses=[{k: c[k] for k in ("id", "title", "description", "author", "count", "course", "courseSHA")} for c in courses])
    # Catalogue text remains data even when an author includes HTML in a title.
    spec_json = json.dumps(spec).replace("<", "\\u003c")
    html = f'''<!doctype html>
<!-- SPDX-License-Identifier: GPL-3.0-only -->
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#ffcba4">
<title>Install TATER for SLOOP 2.8.5</title>
<link rel="icon" type="image/png" sizes="64x64" href="tater-icon.png">
<link rel="stylesheet" href="installer.css">
</head>
<body>
<main>
{body}
</main>
<script type="module">
import * as api from "./runtime.js";
import {{attachTater}} from "./page.js";
const spec = {spec_json};
attachTater(api, spec);
if ("serviceWorker" in navigator) navigator.serviceWorker.register("../sw.js").catch(() => {{}});
</script>
</body>
</html>
'''
    for credit in ("SLOOP 2.8.5 by isod89", "Leo Kuroshita", "Hügelton Instruments", "Hügelton Sample Pack"):
        if credit not in html:
            raise ValueError(f"required upstream credit missing: {credit}")
    page.write_text(html)
    credits = (assets / "credits.html").read_text()
    (page.parent / "credits.html").write_text(replace_one(credits, "__AUTHOR_CREDITS__", "\n".join(map(credits_section, courses))))
    installer_files = ["boot.js", "course.js", "page.js", "runtime.js", "installer.css", "tater.png", "tater-icon.png", "lesson-sans.woff"]
    for name in installer_files:
        shutil.copy(assets / name, app / "installer" / name)
    installer_files.append("credits.html")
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
    offline.append("editor/sloop-editor.html")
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
