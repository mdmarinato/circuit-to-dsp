"""Run an opt-in Schmitt Studio preview bound to the IPv4 loopback."""

import argparse
from http.server import ThreadingHTTPServer
from pathlib import Path
import sys
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app import ConverterHandler


class SchmittExperiment(ConverterHandler):
    def do_GET(self):
        route = urlsplit(self.route)
        if route.path in ("/", "/studio") and parse_qs(route.query).get("schmitt") == ["worklet"]:
            html = (ROOT / "web/circuit-studio.html").read_bytes()
            marker = b'<div id="generated-keys" hidden>'
            if html.count(marker) != 1:
                self.send_error(500, "Missing Schmitt preview mount")
                return
            self.reply(200, "text/html; charset=utf-8", html.replace(marker,
                       b'<div id="generated-keys" data-schmitt-experiment hidden>'
                       b'<p>Local experiment: deterministic keyboard. <a href="./">Use regular keyboard</a>.</p>'))
            return
        if route.path in ("/schmitt-dsp.mjs", "/schmitt-live.mjs", "/schmitt-live-worklet.mjs"):
            self.reply(200, "text/javascript; charset=utf-8",
                       (ROOT / "web" / route.path[1:]).read_bytes())
            return
        super().do_GET()


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--port", type=int, default=34785)
    args = cli.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", args.port), SchmittExperiment) as server:
        print(f"Schmitt preview: http://127.0.0.1:{server.server_port}/?schmitt=worklet", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
