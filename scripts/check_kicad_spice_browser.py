"""Verify exact exporter bytes in Studio against independent SPICE decks."""

from hashlib import sha256
from http.server import HTTPServer
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app import ConverterHandler
from circuit2vult.validate import compare_filter

# Fixed trusted circuits independently specified from the authored schematic
# dimensions. Do not build the oracle from a parsed upload or a browser graph.
REFERENCE = {
    "rc": ".netlist\nR1 in out 10k\nC1 out 0 100n\n.end",
    "high_pass": ".netlist\nC1 in out 100n\nR1 out 0 10k\n.end",
    "series_rlc": ".netlist\nR1 in stage 300\nL1 stage out 100m\nC1 out 0 100n\n.end",
}
NEGATIVES = ("sallen_key", "diode_ac_coupled")


def official_spice_export(name, output):
    fixture = ROOT / "fixtures/kicad" / f"{name}.kicad_sch"
    subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "spice",
                    "-o", output, fixture], check=True, capture_output=True, timeout=30)


if __name__ == "__main__":
    with TemporaryDirectory() as temp, HTTPServer(("127.0.0.1", 0), ConverterHandler) as server:
        folder = Path(temp)
        for name in (*REFERENCE, *NEGATIVES):
            official_spice_export(name, folder / f"{name}.cir")
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            subprocess.run(["node", ROOT / "scripts/check_kicad_spice_browser.cjs",
                            f"http://127.0.0.1:{server.server_port}/", folder, folder / "downloads"],
                           check=True, cwd=ROOT, timeout=100)
            for mount in ("root", "submount"):
                result = folder / "downloads" / os.getenv("C2DSP_BROWSER", "chromium") / mount
                measurements = []
                for name, deck in REFERENCE.items():
                    source = (result / f"{name}.vult").read_text()
                    report = compare_filter(name, deck, source)
                    assert report.passou, (name, report.detalhes["errors"])
                    measurements.append({
                        "case": name,
                        "source_sha256": sha256((folder / f"{name}.cir").read_bytes()).hexdigest(),
                        "vult_sha256": sha256(source.encode()).hexdigest(),
                        "kernel_sha256": report.detalhes["kernel_sha256"],
                        "errors": report.detalhes["errors"],
                    })
                print(json.dumps({"mount": mount, "independent_ngspice": measurements}, indent=2))
        finally:
            server.shutdown()
