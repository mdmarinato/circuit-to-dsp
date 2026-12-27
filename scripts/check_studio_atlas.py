"""Exercise the same Studio Library on both service mounts and as a local file."""
from http.server import HTTPServer
from pathlib import Path
import subprocess
import sys
from threading import Thread

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app import ConverterHandler


def check(url):
    subprocess.run(
        ["node", ROOT / "scripts/check_studio_atlas.cjs", url],
        cwd=ROOT, timeout=90, check=True,
    )


if __name__ == "__main__":
    with HTTPServer(("127.0.0.1", 0), ConverterHandler) as server:
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            for mount in ("", "/circuit2vult"):
                check(f"http://127.0.0.1:{server.server_port}{mount}/")
        finally:
            server.shutdown()
    check((ROOT / "web" / "circuit-studio.html").as_uri())
