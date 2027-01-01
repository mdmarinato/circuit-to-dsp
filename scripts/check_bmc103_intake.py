"""Audit the original BMC103 clipper bank, without inferring missing hardware evidence."""
import argparse
import json
import subprocess
import sys
from hashlib import sha256
from http.server import HTTPServer
from pathlib import Path
from threading import Thread

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.check_super_scanner_intake import Quiet, call

HASHES = {
    "index.html": "a4a31c8a133857f363616547b34a080f562af6760cd853c4af9c3c6c0a07dcb8",
    "documentation.pdf": "68c7cef2d5e145641aac558cad074239ee3770b6f3b7a2ebca15950e59dddc1e",
}


def pinned(directory):
    result = {}
    for name, digest in HASHES.items():
        p = Path(directory) / name
        if p.is_symlink() or not p.is_file():
            raise ValueError("Missing exact original source")
        raw = p.read_bytes()
        if sha256(raw).hexdigest() != digest:
            raise ValueError("Original source differs")
        result[name] = raw
    return result


def measure(directory):
    f = pinned(directory)
    text = subprocess.check_output(
        ["pdftotext", "-layout", str(directory / "documentation.pdf"), "-"],
        text=True, timeout=30,
    )
    flat = " ".join(text.split())
    for phrase in ("Last updated March 20, 2023", "four clipper/distortion circuits",
                   "The inputs are normalized", "3mm red LED",
                   "270K 1", "PJ-323M"):
        if phrase not in flat:
            raise ValueError("Original revision evidence differs")
    with HTTPServer(("127.0.0.1", 0), Quiet) as server:
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            result = {route: call(server.server_address, route, f["documentation.pdf"], "application/pdf")
                      for route in ("/circuit-graph", "/schematic-review?page=2", "/convert")}
        finally:
            server.shutdown()
            worker.join()
    if result["/circuit-graph"]["http"] != 422 or result["/convert"]["http"] != 422:
        raise ValueError("Unqualified original unexpectedly accepted")
    return {
        "scope": "original_BMC103_visible_schematic_and_BOM_discrepancy",
        "source_sha256": HASHES, "source_revision": "2023-03-20",
        "author_pdf": result, "schematic_page": 2, "bom_page": 3,
        "visible_cells": [
            {"input": 1, "type": "hard", "diode": "1N4148", "input_ohm": 100000,
             "divider_shunt_ohm": 1200000, "makeup_feedback_ohm": 1200000},
            {"input": 2, "type": "hard", "diode": "red LED unspecified", "input_ohm": 100000,
             "divider_shunt_ohm": 220000, "makeup_feedback_ohm": 270000},
            {"input": 3, "type": "soft", "diode": "1N4148", "input_ohm": 100000,
             "clip_feedback_ohm": 22000, "makeup_feedback_ohm": 1200000},
            {"input": 4, "type": "soft", "diode": "red LED unspecified", "input_ohm": 100000,
             "clip_feedback_ohm": 33000, "makeup_feedback_ohm": 330000},
        ],
        "makeup_input_ohm": 100000, "output_series_ohm": 1000,
        "visible_input_normal_edges": [[1, 2], [2, 3], [3, 4]],
        "bom_270k_quantity": 1, "bom_330k_quantity": 0,
        "installed_soft_LED_makeup_ohm": None, "red_LED_orderable": None,
        "physical_jack_pin_assignment_qualified": False,
        "native_pin_net_export_qualified": False,
        "whole_circuit_DSP_qualified": False, "physical_fidelity": "not_run",
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--directory", type=Path, required=True)
    print(json.dumps(measure(p.parse_args().directory), sort_keys=True,
                     separators=(",", ":"), allow_nan=False))
