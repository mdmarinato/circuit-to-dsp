"""Audit original BMC094 eight-channel schematic and assembly variants."""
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
    "index.html": "0ee91ba9ade99f9cbaeca9fed8fa5e74ea931edafc4735830c5dab53916e14f5",
    "documentation.pdf": "83469e5af52f90fd5ad3194381c24ed072c63a620d5c64436097aec4de92e8e4",
}


def pinned(directory):
    result = {}
    for name, digest in HASHES.items():
        p = Path(directory) / name
        if p.is_symlink() or not p.is_file():
            raise ValueError("Missing exact author source")
        raw = p.read_bytes()
        if sha256(raw).hexdigest() != digest:
            raise ValueError("Original source differs")
        result[name] = raw
    return result


def measure(directory):
    import fitz
    f = pinned(directory)
    text = subprocess.check_output(["pdftotext", "-layout", str(directory / "documentation.pdf"), "-"],
                                   text=True, timeout=30)
    flat = " ".join(text.split())
    for phrase in ("BMC 094. Trimmed Balanced Outs", "8 channel balanced outputs",
                   "This is repeated 8 times", "TL084", "50K ohm Trimpot", "3296W package",
                   "DB25 PCB measures 100mm x 77mm", "wirepad board measures 100mm x 70mm",
                   "BMC84", "Tascam pinout"):
        if phrase not in flat:
            raise ValueError("Exact source evidence differs")
    with fitz.open(stream=f["documentation.pdf"], filetype="pdf") as doc:
        links = [x.get("uri") for x in doc[2].get_links() if x.get("uri")]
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
        raise ValueError("Unqualified author PDF unexpectedly accepted")
    return {"scope": "original_BMC094_single_channel_schema_eight_channel_variants",
            "source_sha256": HASHES, "schematic_page": 2, "bom_page": 3,
            "author_pdf": result, "assembly_variants": ["wirepad", "DB25_Tascam_named_not_numbered"],
            "schematic_visible_channels": 1, "author_repeated_channels": 8,
            "bom_TL084_packages": 4, "bom_TL084_DIP_pins": 14,
            "input_series_ohm": 68000, "nominal_trimmer_ohm": 50000,
            "optional_mic_trimmer_ohm": 10000, "visible_wiper_shorted_to_ground_end": True,
            "visible_positive_buffer_pins": [2, 3, 1], "visible_negative_inverter_pins": [13, 12, 14],
            "inverter_equal_resistors_ohm": 10000, "per_leg_series_ohm": 100,
            "per_leg_parallel_capacitors_f": [10e-6, 10e-9],
            "power_filter_prose_only": {"series_ohm": 10, "rail_cap_f": 10e-6, "package_bypass_f": 10e-9},
            "calibration_text_BMC84_vs_cover_BMC094": True,
            "wirepad_PCB_size_mm": [100, 70], "DB25_PCB_size_mm": [100, 77],
            "author_BOM_links": links, "native_DB25_numbered_mapping_obtained": False,
            "native_pin_net_export_qualified": False, "board_ground_fill_continuity_qualified": False,
            "whole_circuit_DSP_qualified": False, "physical_fidelity": "not_run"}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--directory", type=Path, required=True)
    print(json.dumps(measure(p.parse_args().directory), sort_keys=True, separators=(",", ":"), allow_nan=False))
