"""Read-only catalog evidence for one byte-identified CircuitJS timer drawing."""

from hashlib import sha256

DRAWING_SHA256 = "3b06c96614a7414c7c9fd572d4865f96f10f56d53e5e2c17b44ef9e1040e59da"
REVISION = "602b43ac2c3b17ca7afcd6a2649ead84bec6054f"
DRAWING_PATH = "ts/public/circuits/555square.txt"


def timer_feedback_inspection(raw, text):
    """Exact-source lookup, not a general 555 parser or netlist generator."""
    decoded_sha = sha256(text.encode("utf-8")).hexdigest()
    if decoded_sha != DRAWING_SHA256:
        return None
    return {
        "kind": "circuitjs_timer_feedback_inspection",
        "inspection": {
            "scope": "catalog_555_output_feedback_inspection_only",
            "source_sha256": sha256(raw).hexdigest(),
            "decoded_sha256": decoded_sha,
            "catalog_source": {"repository": "pfalstad/circuitjs1", "revision": REVISION, "path": DRAWING_PATH},
            "simulation_executed": False,
            "export_ready": False,
            "timer": {"line": 10, "symbol": "555", "timing_feedback": "OUT", "discharge_pin_connected": False},
            "supply": {"line": 8, "volts": 10},
            "timing_capacitor": {"line": 4, "farads": 300e-9, "saved_voltage_v": .001},
            "resistive_paths": {
                "output_to_timing": {"line": 15, "ohms": 10_000},
                "supply_to_timing": {"line": 6, "ohms": 1_000_000},
            },
        },
        "message": ("Catalog 555 inspected. The timing capacitor is fed from OUT through 10 kΩ; "
                    "the DISCH pin is not connected. No simulation or DSP export was run. "
                    "The previous circuit remains active."),
    }
