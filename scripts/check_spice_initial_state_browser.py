"""Run the SPICE initial-state intake regression on both mounts and offline."""

import argparse
from http.server import HTTPServer
from pathlib import Path
import subprocess
from threading import Thread

from app import ConverterHandler

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="the exact pinned external RC discharge deck")
    args = parser.parse_args()
    with HTTPServer(("127.0.0.1", 0), ConverterHandler) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            origin = f"http://127.0.0.1:{server.server_port}"
            subprocess.run(["node", "scripts/check_spice_initial_state_browser.cjs", str(args.source.resolve()),
                            origin + "/", origin + "/circuit2vult/", (ROOT / "web/circuit-studio.html").as_uri()],
                           cwd=ROOT, timeout=90, check=True)
        finally:
            server.shutdown()
            thread.join()


if __name__ == "__main__":
    main()
