"""Exercise the same local Studio upload a musician uses, using actual KiCad XML."""

from http.server import HTTPServer
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app import ConverterHandler
from circuit2vult.kicad_leveler import export_pair


if __name__ == "__main__":
    with TemporaryDirectory() as work, HTTPServer(("127.0.0.1", 0), ConverterHandler) as server:
        path = Path(work)
        schematic = ROOT / "fixtures/kicad/two_reservoir_leveler.kicad_sch"
        xml, _ = export_pair(schematic.read_bytes(), path)
        source = path / "native-leveler.xml"
        source.write_bytes(xml)
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            for mount in ("", "/circuit2vult"):
                subprocess.run(["node", ROOT / "scripts/check_kicad_leveler_browser.cjs",
                                f"http://127.0.0.1:{server.server_port}{mount}/", source,
                                ROOT / "fixtures/factory/two-reservoir-leveler.cir"],
                               cwd=ROOT, timeout=70, check=True)
        finally:
            server.shutdown()
