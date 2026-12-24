"""Run the isolated POC-01 browser gate over both app mounts and file://."""
from http.server import HTTPServer
from pathlib import Path
import subprocess
import sys
from threading import Thread

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app import ConverterHandler


def check(*urls):
    subprocess.run(
        ["node", ROOT / "scripts/check_poc01_browser.cjs", *urls],
        cwd=ROOT, timeout=90, check=True,
    )


if __name__ == "__main__":
    with HTTPServer(("127.0.0.1", 0), ConverterHandler) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            for prefix in ("", "/circuit2vult"):
                base = f"http://127.0.0.1:{server.server_port}{prefix}"
                check(base + "/references/poc-01", base + "/", base + "/references/poc-00")
        finally:
            server.shutdown()
    check((ROOT / "web/references/poc-01.html").as_uri())
