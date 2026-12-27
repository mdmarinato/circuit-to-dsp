"""Exercise the experimental Studio keyboard over the loopback Chromium graph."""

from pathlib import Path
import subprocess
from threading import Thread
from http.server import ThreadingHTTPServer

from serve_schmitt_experiment import SchmittExperiment

ROOT = Path(__file__).resolve().parents[1]


if __name__ == "__main__":
    with ThreadingHTTPServer(("127.0.0.1", 0), SchmittExperiment) as server:
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            subprocess.run(["node", ROOT / "scripts/check_schmitt_live.cjs",
                            f"http://127.0.0.1:{server.server_port}/"],
                           cwd=ROOT, timeout=150, check=True)
        finally:
            server.shutdown()
            worker.join()
