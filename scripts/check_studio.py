"""Run the Studio, Vult and ngspice checks with a local Chromium instance."""

import base64
import ctypes
from http.server import HTTPServer
import hashlib
from importlib.util import find_spec
from io import BytesIO
import json
import shutil
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from threading import Thread

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
from app import ConverterHandler
from converter import analyze, analyze_graph, analyze_netlist
from scripts.review_raster_rc import propose_scan, review_image
from monotron_audit import audit_monotron
from test_pdf_intake import mixed_pdf, scan_pdf
from test_vector_topology import vector_fixture
from spice_decks import ac_deck, korg_variants

FREQUENCIES = (125, 500, 2000, 6000, 12000)


def spice_responses(variants):
    spice = ctypes.CDLL("libngspice.so.0")
    spice.ngSpice_Init(*([None] * 7))

    def command(text):
        if spice.ngSpice_Command(text.encode()):
            raise RuntimeError(f"ngspice command failed: {text}")

    responses = {}
    with tempfile.TemporaryDirectory() as tmp:
        circuit = Path(tmp) / "branch.cir"
        result = Path(tmp) / "response.txt"
        for name, netlist in variants.items():
            circuit.write_text(ac_deck(netlist))
            command(f"source {circuit}")
            readings = []
            for frequency in FREQUENCIES:
                # The trapezoidal companion models use the bilinear transform.
                warped = 48_000 / math.pi * math.tan(math.pi * frequency / 48_000)
                command(f"ac lin 1 {warped:.12g} {warped:.12g}")
                result.unlink(missing_ok=True)
                command(f"wrdata {result} v(out)")
                actual, real, imag = map(float, result.read_text().split())
                if not math.isclose(actual, warped, rel_tol=1e-8):
                    raise ValueError("ngspice returned an unexpected frequency")
                gain = 20 * math.log10(math.hypot(real, imag))
                phase = math.degrees(math.atan2(imag, real))
                readings.append([frequency, gain, phase])
            responses[name] = readings
    return responses


if __name__ == "__main__":
    audit = audit_monotron()
    if not audit["netlist"] or audit_monotron(open_wire=True)["netlist"] is not None:
        raise SystemExit("The intact and open Korg fixtures disagree with the audit gate.")
    graph_export = analyze_graph(audit["graph"], None)
    netlist_export = analyze_netlist(audit["netlist"].encode())
    if graph_export["kind"] != "parallel_rc" or graph_export["source"] != netlist_export["source"]:
        raise SystemExit("The audited graph and its netlist must produce identical parallel RC Vult.")
    with HTTPServer(("127.0.0.1", 0), ConverterHandler) as server:
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            ladder = (ROOT / "examples/loaded_rc.cir").read_text()
            rlc = (ROOT / "examples/series_rlc.cir").read_text()
            sallen_key = (ROOT / "examples/sallen_key.cir").read_text()
            request = {
                "url": f"http://127.0.0.1:{server.server_port}" + ("/circuit2vult" if os.getenv("CIRCUIT_PREFIX") == "1" else ""),
                "spice": spice_responses({
                    **korg_variants(audit),
                    "22k": ladder,
                    "44k": ladder.replace("22k", "44k"),
                    "rlc": rlc,
                    "rlc_changed": rlc.replace("100m", "200m"),
                    "sallen_key": sallen_key,
                    "sallen_key_changed": sallen_key.replace("20n", "40n"),
                }),
                "rotated_pdf": base64.b64encode(
                    vector_fixture(rotation=270, routed_wire="bent")
                ).decode("ascii"),
                "open_path_pdf": base64.b64encode(vector_fixture(routed_wire="gap")).decode("ascii"),
                "scan_pdf": base64.b64encode(scan_pdf()).decode("ascii"),
                "mixed_pdf": base64.b64encode(mixed_pdf()).decode("ascii"),
            }
            fixtures = ROOT / "fixtures/raster"
            annotation = json.loads((fixtures / "high_pass_scan_review.json").read_text())
            scan = fixtures / "high_pass_scan.pdf"
            annotation["pdf_sha256"] = hashlib.sha256(scan.read_bytes()).hexdigest()
            request["image_selection"] = {key: annotation[key] for key in ("symbol_region", "net_anchors")}
            image = review_image(scan, annotation)
            request["image_uploads"] = {}
            for extension, encoding in (("png", "PNG"), ("jpeg", "JPEG"), ("gif", "GIF")):
                output = BytesIO()
                image.save(output, format=encoding)
                request["image_uploads"][extension] = base64.b64encode(output.getvalue()).decode("ascii")
            if find_spec("cv2") and shutil.which("tesseract"):
                request["raster_reports"] = {}
                for variant in ("high_pass_scan", "high_pass_open_scan"):
                    scan = fixtures / f"{variant}.pdf"
                    annotation["pdf_sha256"] = hashlib.sha256(scan.read_bytes()).hexdigest()
                    request["raster_reports"][variant] = propose_scan(scan, annotation)
                request["raster_vult"] = {
                    "high_pass_scan": analyze(ROOT / "fixtures/kicad/high_pass.pdf")["source"],
                    "low_pass_scan": analyze(ROOT / "fixtures/kicad/rc_mono_no_popups.pdf")["source"],
                }
            subprocess.run(["node", ROOT / "scripts/check_studio.cjs"], cwd=ROOT,
                           input=json.dumps(request), text=True, check=True)
        finally:
            server.shutdown()
            worker.join()
