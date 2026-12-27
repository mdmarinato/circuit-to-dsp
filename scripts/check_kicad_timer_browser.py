"""Test generated audio from the authored KiCad XML in loopback Studio."""

from http.server import HTTPServer
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app import ConverterHandler


if __name__ == "__main__":
    native = ROOT / "fixtures/kicad/two_timer.xml"
    text = ROOT / "fixtures/factory/two-timer-oscillator.cir"
    with TemporaryDirectory() as folder:
        bad, unmarked = Path(folder, "wrong-reset.xml"), Path(folder, "no-annotation.xml")
        tree = ET.parse(native)
        high, ground = (tree.find(f"nets/net[@name='/{name}']") for name in ("vcc", "GND"))
        reset = high.find("node[@ref='U2'][@pin='5']")
        high.remove(reset)
        ground.append(reset)
        tree.write(bad, encoding="utf-8", xml_declaration=True)
        tree = ET.parse(native)
        for parent in tree.iter():
            for entry in list(parent):
                if entry.get("name") == "C2DSP_TIMER":
                    parent.remove(entry)
        tree.write(unmarked, encoding="utf-8", xml_declaration=True)
        with HTTPServer(("127.0.0.1", 0), ConverterHandler) as server:
            worker = Thread(target=server.serve_forever, daemon=True)
            worker.start()
            try:
                for mount in ("", "/circuit2vult"):
                    subprocess.run(["node", ROOT / "scripts/check_kicad_timer_browser.cjs",
                                    f"http://127.0.0.1:{server.server_port}{mount}/",
                                    text, native, bad, unmarked], cwd=ROOT, timeout=60, check=True)
            finally:
                server.shutdown()
