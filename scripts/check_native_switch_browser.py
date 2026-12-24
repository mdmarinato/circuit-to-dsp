"""Qualify native switch-report ownership on the two hosted Studio entry points."""
from http.server import HTTPServer
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]
from app import ConverterHandler
from test_native_self_sensing_sw import SOURCE


def main():
    with HTTPServer(("127.0.0.1", 0), ConverterHandler) as server, TemporaryDirectory() as tmp:
        fixture = Path(tmp) / "authored-switch.cir"
        fixture.write_bytes(SOURCE)
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            subprocess.run(
                ["node", "scripts/check_native_switch_browser.cjs",
                 f"http://127.0.0.1:{server.server_port}", str(fixture)],
                cwd=ROOT, check=True, timeout=90,
            )
        finally:
            server.shutdown()
            thread.join()


if __name__ == "__main__":
    main()
