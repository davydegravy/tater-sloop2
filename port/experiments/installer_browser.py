#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Exercise the generated installer UI in isolated headless Chrome with a fake Web MIDI FM-1."""

import argparse
from functools import partial
from html import unescape
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import threading
from unittest.mock import patch

FIXTURE = Path(__file__).with_name("installer_browser_fixture.js").read_text()
PORT = Path(__file__).resolve().parents[1]
GUEST_ID = "browser-fixture"
sys.path.insert(0, str(PORT))


def build_guest_site(site, temporary):
    """Build a private two-author variant using the same release and catalogue renderer."""
    import build_install_page as builder
    from tater_course4 import parse_course
    from tater_course_stream import write_transfer

    page = site / "webapp/installer/index.html"
    spec = json.loads(re.search(r"^const spec = (\{[^\n]*\});$", page.read_text(), re.MULTILINE)[1])
    course = page.parent / spec["courses"][0]["course"]
    lessons, song = parse_course(course.read_bytes())
    guest = write_transfer([(1, "Playing a phrase", lessons[0])], song, "sloop-2.8.5")
    assets = temporary / "installer"
    shutil.copytree(PORT / "installer", assets)
    (assets / "packs").mkdir(exist_ok=True)
    (assets / "packs/browser-fixture.tater").write_bytes(guest)
    catalog = assets / "catalog.json"
    entries = json.loads(catalog.read_text())
    entries.append(dict(id=GUEST_ID, title="Playing a phrase", author="Guest author",
                        description="One lesson for the private browser test.",
                        pack="browser-fixture.tater", sha256=builder.digest(guest)))
    catalog.write_text(json.dumps(entries))
    release = temporary / "release"
    shutil.copytree(site / "licenses", release)
    sums = release / "SHA256SUMS"
    shutil.copyfile(site / "firmware/SHA256SUMS", sums)
    output = temporary / "site"
    load_catalog = builder.load_catalog
    with patch.object(builder, "load_catalog", lambda _, image: load_catalog(assets, image)):
        builder.build(page.parent / spec["firmware"], course, sums, output)
    return output


class FakeMidiPage(SimpleHTTPRequestHandler):
    def do_GET(self):
        path, _, query = self.path.partition("?")
        if path in ("/webapp/installer/", "/webapp/installer/index.html"):
            html = (Path(self.directory) / "webapp/installer/index.html").read_text()
            ids = [c["id"] for c in json.loads((PORT / "installer/catalog.json").read_text())]
            if query == "guest":
                ids.append(GUEST_ID)
            expected = "window.expectedCourseIds = " + json.dumps(ids) + ";\n"
            data = html.replace("<head>", "<head><script>\n" + expected + FIXTURE + "\n</script>", 1).encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        else:
            super().do_GET()

    def log_message(self, fmt, *args):
        pass


def run_browser(site, chrome, query=""):
    installer = site / "webapp/installer"
    for source in [installer / "index.html", *installer.glob("*.js")]:
        if re.search(r"(?<![\w$.])(?:(?:window|globalThis)\.)?confirm\s*\(", source.read_text()):
            raise SystemExit(f"Native browser confirmation in {source.name}. Use the installer dialog.")
    handler = partial(FakeMidiPage, directory=str(site))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as http, tempfile.TemporaryDirectory() as profile:
        thread = threading.Thread(target=http.serve_forever, daemon=True)
        thread.start()
        try:
            result = subprocess.run([chrome, "--headless", "--disable-gpu", "--no-first-run",
                                     "--disable-background-networking", "--disable-dev-shm-usage", "--no-sandbox",
                                     "--user-data-dir=" + profile, "--dump-dom", "--virtual-time-budget=100000",
                                     f"http://127.0.0.1:{http.server_port}/webapp/installer/{query}"],
                                    capture_output=True, text=True, timeout=120)
        finally:
            http.shutdown()
            thread.join()
    verdict = re.search(r'<html[^>]*data-test-result="([^"]*)"', result.stdout)
    if result.returncode or not verdict or verdict[1] != "PASS":
        raise SystemExit(unescape(verdict[1]) if verdict else
                         f"Chrome exit {result.returncode}, no completion result. {result.stderr[-700:]}")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("site", type=Path)
    p.add_argument("--chrome", default=shutil.which("google-chrome") or shutil.which("chromium") or
                   "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
    args = p.parse_args()
    site = args.site.resolve()
    run_browser(site, args.chrome)
    with tempfile.TemporaryDirectory() as temporary:
        run_browser(build_guest_site(site, Path(temporary)), args.chrome, "?guest")
    print("Chrome fake MIDI passed: both supported m-bootloader chips, incompatible device refusal,"
          " in-page confirmation and cancellation, marker-free firmware reads, verified lesson status after restart,"
          " exact transfers for two selected courses, wrong file rejection, existing progress and interrupted transfer retry.")


if __name__ == "__main__":
    main()
