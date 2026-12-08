#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Exercise the generated installer UI in isolated headless Chrome with a fake Web MIDI FM-1."""

import argparse
from functools import partial
from html import unescape
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import threading

FIXTURE = Path(__file__).with_name("installer_browser_fixture.js").read_text()


class FakeMidiPage(SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path in ("/webapp/installer/", "/webapp/installer/index.html"):
            html = (Path(self.directory) / "webapp/installer/index.html").read_text()
            data = html.replace("<head>", "<head><script>\n" + FIXTURE + "\n</script>", 1).encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        else:
            super().do_GET()

    def log_message(self, fmt, *args):
        pass


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("site", type=Path)
    p.add_argument("--chrome", default=shutil.which("google-chrome") or shutil.which("chromium") or
                   "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
    args = p.parse_args()
    handler = partial(FakeMidiPage, directory=str(args.site.resolve()))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as http, tempfile.TemporaryDirectory() as profile:
        thread = threading.Thread(target=http.serve_forever, daemon=True)
        thread.start()
        try:
            result = subprocess.run([args.chrome, "--headless", "--disable-gpu", "--no-first-run",
                                     "--disable-background-networking", "--disable-dev-shm-usage", "--no-sandbox",
                                     "--user-data-dir=" + profile, "--dump-dom", "--virtual-time-budget=100000",
                                     f"http://127.0.0.1:{http.server_port}/webapp/installer/"],
                                    capture_output=True, text=True, timeout=120)
        finally:
            http.shutdown()
            thread.join()
    verdict = re.search(r'<html[^>]*data-test-result="([^"]*)"', result.stdout)
    if result.returncode or not verdict or verdict[1] != "PASS":
        raise SystemExit(unescape(verdict[1]) if verdict else
                         f"Chrome exit {result.returncode}, no completion result. {result.stderr[-700:]}")
    print("Chrome fake MIDI passed: stock two-stage install, both supported m-bootloader flash chips, chip/key refusal,"
          " cancellation, exact marker-free firmware reads, full course byte comparison, incompatible firmware,"
          " occupied/changed slots, existing progress, interrupted transfer and retry.")


if __name__ == "__main__":
    main()
