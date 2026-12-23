"""Exercise generated panels; C2DSP_SCHMITT_MODE=offline limits runs to Schmitt offline."""

from http.server import HTTPServer
from pathlib import Path
import os
import subprocess
import sys
from threading import Thread

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app import ConverterHandler


if __name__ == "__main__":
    mode = os.environ.get("C2DSP_SCHMITT_MODE", "live+offline")
    if mode not in {"live+offline", "offline"}:
        raise SystemExit("C2DSP_SCHMITT_MODE must be live+offline or offline")
    smokes = [
        ("check_synth_browser.cjs", "schmitt-oscillator.cir"),
        ("check_compressor_browser.cjs", "feedforward-compressor.cir"),
        ("check_drive_browser.cjs", "antiparallel-drive.cir"),
        ("check_drive_browser.cjs", "../kicad/diode_drive.xml"),
        ("check_drive_browser.cjs", "two-reservoir-leveler.cir"),
        ("check_timer_pair_browser.cjs", "two-timer-oscillator.cir"),
    ]
    if mode == "offline":
        # Compressors and drives still use host playback in their own smokes.
        smokes = smokes[:1]
    with HTTPServer(("127.0.0.1", 0), ConverterHandler) as server:
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        failures = []
        try:
            for mount in ("", "/circuit2vult"):
                for smoke, fixture in smokes:
                    result = subprocess.run([
                        "node", ROOT / "scripts" / smoke,
                        f"http://127.0.0.1:{server.server_port}{mount}/",
                        ROOT / "fixtures/factory" / fixture,
                    ], cwd=ROOT, check=mode != "offline")
                    if result.returncode:
                        failures.append(f"{mount}/{smoke}")
        finally:
            server.shutdown()
            worker.join()
    if failures:
        raise SystemExit("Offline qualification failed on: " + ", ".join(failures))
