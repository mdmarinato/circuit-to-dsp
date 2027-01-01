"""Run the Studio, Vult and ngspice checks with a local Chromium instance."""

import base64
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
from threading import Thread

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
from app import ConverterHandler
from circuit2dsp.converter import analyze, analyze_graph, analyze_netlist
from scripts.review_raster_rc import propose_scan, review_image
from circuit2dsp.monotron_audit import audit_monotron
from test_pdf_intake import mixed_pdf, scan_pdf
from test_vector_topology import vector_fixture
from spice_decks import ac_responses, korg_variants

FREQUENCIES = (125, 500, 2000, 6000, 12000)


def spice_responses(variants):
    # The trapezoidal companion models use the bilinear transform.
    warped = [48_000 / math.pi * math.tan(math.pi * frequency / 48_000) for frequency in FREQUENCIES]
    return {
        name: [[frequency, 20 * math.log10(abs(value)), math.degrees(math.atan2(value.imag, value.real))]
               for frequency, value in zip(FREQUENCIES, values)]
        for name, values in ac_responses(variants, warped).items()
    }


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
            rlc_band_pass = (ROOT / "examples/series_rlc_band_pass.cir").read_text()
            rlc_high_pass = (ROOT / "examples/series_rlc_high_pass.cir").read_text()
            sallen_key = (ROOT / "examples/sallen_key.cir").read_text()
            request = {
                "url": f"http://127.0.0.1:{server.server_port}" + ("/circuit2vult" if os.getenv("CIRCUIT_PREFIX") == "1" else ""),
                "spice": spice_responses({
                    **korg_variants(audit),
                    "22k": ladder,
                    "44k": ladder.replace("22k", "44k"),
                    "rlc": rlc,
                    "rlc_changed": rlc.replace("100m", "200m"),
                    "rlc_band_pass": rlc_band_pass,
                    "rlc_band_pass_changed": rlc_band_pass.replace("100m", "200m"),
                    "rlc_high_pass": rlc_high_pass,
                    "rlc_high_pass_changed": rlc_high_pass.replace("100m", "200m"),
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
            if find_spec("cv2") and shutil.which("tesseract"):
                from test_sketch import divider
                from scripts.check_deployment import check

                check(f"http://127.0.0.1:{server.server_port}/circuit2vult")

                for key, drawing in (("divider", divider()), ("broken", divider(12, True))):
                    output = BytesIO()
                    drawing.save(output, format="PNG")
                    request[key] = base64.b64encode(output.getvalue()).decode("ascii")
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
            origin = f"http://127.0.0.1:{server.server_port}"
            # Authored circuit refusal/recovery checks do not require the external
            # pinned deck. CI exercises both mounts and the standalone page.
            subprocess.run(["node", ROOT / "scripts/check_spice_initial_state_browser.cjs",
                            "--owned-only", origin + "/", origin + "/circuit2vult/",
                            (ROOT / "web/circuit-studio.html").as_uri()],
                           cwd=ROOT, check=True, timeout=240)
            subprocess.run(["node", ROOT / "scripts/check_harald_710a_browser.cjs",
                            origin + "/", origin + "/circuit2vult/",
                            (ROOT / "web/circuit-studio.html").as_uri()],
                           cwd=ROOT, check=True, timeout=120)
            subprocess.run(["node", ROOT / "scripts/check_scoped_adder_browser.cjs",
                            origin + "/scoped-adder.html", origin + "/circuit2vult/scoped-adder.html",
                            (ROOT / "web/scoped-adder.html").as_uri()],
                           cwd=ROOT, check=True, timeout=180)
            subprocess.run(["node", ROOT / "scripts/check_scoped_attenuverter_browser.cjs",
                            origin + "/scoped-attenuverter.html", origin + "/circuit2vult/scoped-attenuverter.html",
                            (ROOT / "web/scoped-attenuverter.html").as_uri()],
                           cwd=ROOT, check=True, timeout=180)
            subprocess.run(["node", ROOT / "scripts/check_scoped_bus_driver_browser.cjs",
                            origin + "/scoped-bus-driver.html", origin + "/circuit2vult/scoped-bus-driver.html",
                            (ROOT / "web/scoped-bus-driver.html").as_uri()],
                           cwd=ROOT, check=True, timeout=180)
            subprocess.run(["node", ROOT / "scripts/check_ideal_loaded_blend_browser.cjs",
                            origin + "/ideal-loaded-blend.html", origin + "/circuit2vult/ideal-loaded-blend.html",
                            (ROOT / "web/ideal-loaded-blend.html").as_uri()],
                           cwd=ROOT, check=True, timeout=180)
            subprocess.run(["node", ROOT / "scripts/check_ideal_balanced_coupling_browser.cjs",
                            origin + "/ideal-balanced-coupling.html", origin + "/circuit2vult/ideal-balanced-coupling.html",
                            (ROOT / "web/ideal-balanced-coupling.html").as_uri()],
                           cwd=ROOT, check=True, timeout=180)
            subprocess.run(["node", ROOT / "scripts/check_source_catalog_browser.cjs",
                            origin + "/source-catalog.html", origin + "/circuit2vult/source-catalog.html",
                            (ROOT / "web/source-catalog.html").as_uri()],
                           cwd=ROOT, check=True, timeout=120)
        finally:
            server.shutdown()
            worker.join()
