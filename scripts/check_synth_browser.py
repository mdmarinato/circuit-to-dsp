"""Exercise generated oscillator and compressor panels locally in Chromium."""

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
                for smoke, fixture in (
                    ("check_synth_browser.cjs", "schmitt-oscillator.cir"),
                    ("check_compressor_browser.cjs", "feedforward-compressor.cir"),
                    ("check_drive_browser.cjs", "antiparallel-drive.cir"),
                    ("check_drive_browser.cjs", "../kicad/diode_drive.xml"),
                    ("check_drive_browser.cjs", "two-reservoir-leveler.cir"),
                ):
                    subprocess.run([
                        "node", ROOT / "scripts" / smoke,
                        f"http://127.0.0.1:{server.server_port}{mount}/",
                        ROOT / "fixtures/factory" / fixture,
                    ], cwd=ROOT, check=True)
        finally:
            server.shutdown()
            worker.join()
