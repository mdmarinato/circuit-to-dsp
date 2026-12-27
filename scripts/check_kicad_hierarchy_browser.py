"""Exercise the opt-in local hierarchy viewer with the actual CLI report."""
from http.server import HTTPServer
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]
from app import ConverterHandler
from test_kicad_hierarchy import XML


if __name__ == "__main__":
    with TemporaryDirectory() as directory, HTTPServer(("127.0.0.1", 0), ConverterHandler) as server:
        source = Path(directory) / "hierarchy.xml"
        report = source.with_suffix(".json")
        source.write_bytes(XML)
        report.write_bytes(subprocess.check_output(
            [sys.executable, "-m", "circuit2vult.kicad_hierarchy", str(source)], cwd=ROOT))
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            http = f"http://127.0.0.1:{server.server_port}"
            subprocess.run(["node", "scripts/check_kicad_hierarchy_browser.cjs", str(report),
                            http + "/", http + "/circuit2vult/",
                            (ROOT / "web/circuit-studio.html").as_uri()],
                           cwd=ROOT, timeout=60, check=True)
        finally:
            server.shutdown()
