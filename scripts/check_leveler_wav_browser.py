"""Qualify the musician's local WAV path in both loopback Studio mounts."""

from http.server import HTTPServer
from pathlib import Path
import subprocess
import sys
from threading import Thread

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app import ConverterHandler


if __name__ == "__main__":
    with HTTPServer(("127.0.0.1", 0), ConverterHandler) as server:
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            for mount in ("", "/circuit2vult"):
                subprocess.run(["node", ROOT / "scripts/check_leveler_wav_browser.cjs",
                                f"http://127.0.0.1:{server.server_port}{mount}/",
                                ROOT / "fixtures/factory/two-reservoir-leveler.cir"],
                               cwd=ROOT, timeout=80, check=True)
        finally:
            server.shutdown()
