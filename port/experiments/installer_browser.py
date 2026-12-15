#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Exercise the generated installer UI in isolated headless Chrome with a fake Web MIDI FM-1."""

import argparse
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from time import monotonic, sleep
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
    (assets / "packs/browser-fixture.credits.json").write_text(json.dumps({"credits": [
        {"name": "Guest <em>One</em>", "about": "Loops & <b>fills</b>.", "lessons": [1],
         "videos": [{"title": "Watch <em>this</em>", "url": "https://www.youtube.com/watch?v=abcdefghijk"}]},
        {"name": "Guest Two", "channel": "https://www.youtube.com/@guest"}
    ]}))
    catalog = assets / "catalog.json"
    entries = json.loads(catalog.read_text())
    entries.append(dict(id=GUEST_ID, title="Playing a phrase", author="Guest author", authorUrl="https://example.org/author",
                        description="One lesson for the private browser test.",
                        pack="browser-fixture.tater", sha256=builder.digest(guest)))
    catalog.write_text(json.dumps(entries))
    release = temporary / "release"
    shutil.copytree(site / "licenses", release)
    sums = release / "SHA256SUMS"
    shutil.copyfile(site / "firmware/SHA256SUMS", sums)
    output = temporary / "site"
    load_catalog = builder.load_catalog
    with patch.object(builder, "load_catalog", lambda _, image, **kwargs: load_catalog(assets, image, **kwargs)):
        builder.build(page.parent / spec["firmware"], course, sums, output)
    return output


class FakeMidiPage(SimpleHTTPRequestHandler):
    def do_POST(self):
        if (self.path != "/test-result" or
                self.headers.get("Origin") != f"http://127.0.0.1:{self.server.server_port}"):
            self.send_error(404)
            return
        size = int(self.headers.get("Content-Length", 0))
        if not 0 < size <= 16384:
            self.send_error(400)
            return
        self.server.verdict = self.rfile.read(size).decode("utf-8")
        self.send_response(204)
        self.end_headers()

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
            # Even if the fixture misses a request, never add test traffic to GoatCounter.
            self.send_header("Content-Security-Policy", "connect-src 'self'; img-src 'self'")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        else:
            super().do_GET()

    def log_message(self, fmt, *args):
        pass


@contextmanager
def browser_profile():
    profile = Path(tempfile.mkdtemp(prefix="tater-browser-"))
    try:
        yield str(profile)
    finally:
        # Chrome helpers can finish writing after the main process exits.
        deadline = monotonic() + 4
        while profile.exists():
            try:
                shutil.rmtree(profile)
            except OSError as error:
                if monotonic() >= deadline:
                    print(f"Could not remove temporary Chrome profile {profile}: {error}", file=sys.stderr)
                    break
                sleep(0.1)


def run_browser(site, chrome, query="", width=1280):
    installer = site / "webapp/installer"
    for source in [installer / "index.html", *installer.glob("*.js")]:
        if re.search(r"(?<![\w$.])(?:(?:window|globalThis)\.)?confirm\s*\(", source.read_text()):
            raise SystemExit(f"Native browser confirmation in {source.name}. Use the installer dialog.")
    handler = partial(FakeMidiPage, directory=str(site))
    with (ThreadingHTTPServer(("127.0.0.1", 0), handler) as http,
          browser_profile() as profile, tempfile.TemporaryFile() as logs):
        http.verdict = None
        http.timeout = 0.25
        # HTML dialog close events need rendering frames. Let the browser use its normal clock.
        process = subprocess.Popen([chrome, "--headless", "--disable-gpu", "--no-first-run",
                                    "--disable-background-networking", "--disable-dev-shm-usage", "--no-sandbox",
                                    f"--window-size={width},900", "--user-data-dir=" + profile,
                                    f"http://127.0.0.1:{http.server_port}/webapp/installer/{query}"],
                                   stdout=subprocess.DEVNULL, stderr=logs)
        try:
            deadline = monotonic() + 120
            while http.verdict is None and process.poll() is None and monotonic() < deadline:
                http.handle_request()
            if http.verdict != "PASS":
                logs.seek(0)
                detail = logs.read().decode(errors="replace")[-700:]
                stopped = "timed out" if process.returncode is None else f"exited with {process.returncode}"
                raise SystemExit(http.verdict or f"Chrome {stopped} before reporting a result. {detail}")
        finally:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("site", type=Path)
    p.add_argument("--chrome", default=shutil.which("google-chrome") or shutil.which("chromium") or
                   "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
    args = p.parse_args()
    site = args.site.resolve()
    run_browser(site, args.chrome)
    run_browser(site, args.chrome, "?compact", width=420)
    run_browser(site, args.chrome, "?lang=fr", width=420)
    run_browser(site, args.chrome, "?pack=one-step-early#tater-course", width=420)
    with tempfile.TemporaryDirectory() as temporary:
        run_browser(build_guest_site(site, Path(temporary)), args.chrome, "?guest")
    print("Chrome fake MIDI passed: both supported m-bootloader chips, incompatible device refusal,"
          " in-page confirmation and cancellation, marker-free firmware reads, verified lesson status after restart,"
          " responsive next-step handoff, four-part course overview, plain bylines and bookmarked author pages, exact English, One Step Early, French and guest transfers, wrong file rejection, existing progress and interrupted transfer retry,"
          " intercepted GoatCounter visits and outcomes, local exclusion and blocked analytics.")


if __name__ == "__main__":
    main()
