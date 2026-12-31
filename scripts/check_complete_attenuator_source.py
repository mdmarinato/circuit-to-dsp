"""Reproduce full-source topology and ideal bidirectional DSP using the pinned native CAD."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from circuit2dsp.source_completeness import LEN_POPP_SOURCE, verify_len_popp_topology
from circuit2vult.kicad import export_xml
from circuit2vult.automatic import convert
from scripts.report_rc_fidelity import render_filter

LOADS = (10_000, 100_000, 1_000_000)
DRIVE = np.array([0, .25, -.5, 1, -1, 0, -.125, .75])


def ideal_gain(load):
    # Independent series/shunt circuit reduction.
    parallel = 1200. * (10000. + load) / (11200. + load)
    return parallel / (10000. + parallel) * load / (10000. + load)


def qualify_xml(xml_data):
    report = verify_len_popp_topology(xml_data)
    rows = []
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        source = root / "source.xml"
        source.write_bytes(xml_data)
        for jack in ("J1", "J2"):
            for load in LOADS:
                expected = root / f"ref-{jack}-{load}.cir"
                # Independently authored source pin order; source identifiers
                # must remain exact, while reference net names can differ.
                left, right = ("in", "out") if jack == "J1" else ("out", "in")
                expected.write_text(f"R1 {left} center 10000\nR2 center {right} 10000\n"
                                    f"R3 center 0 1200\nRload out 0 {load}\n")
                out = root / f"out-{jack}-{load}"
                actual = convert(source, out, reference=expected, attenuator_input=jack,
                                 output_load_ohms=load)
                if actual["status"] != "passed" or actual["hardware"] != "not_run":
                    raise ValueError("Scoped conversion did not pass.")
                if actual["reference"]["status"] != "matched":
                    raise ValueError("Source model and independent netlist disagree.")
                graph = actual["graph"]
                origins = [p["origin"] for p in graph["components"]]
                if (len(origins) != 4
                        or {o.get("reference") for o in origins if o["kind"] == "kicad"} != {"R1", "R2", "R3"}
                        or origins[-1] != {"kind": "application_assumption", "role": "output_load", "load_ohms": load}):
                    raise ValueError("Source resistors or explicit external load were lost.")
                if len(actual["native_attenuator"]["contacts"]) != 12:
                    raise ValueError("Source contact evidence was lost.")
                source_text = (out / "Circuit.vult").read_text()
                values, kernel = render_filter(source_text, DRIVE)
                error = float(np.max(np.abs(values-ideal_gain(load)*DRIVE)))
                if not np.isfinite(error) or error > 1e-8:
                    raise ValueError("Compiled output misses the independent loaded gain.")
                rows.append({"input_jack": jack, "load_ohms": load,
                             "gain": ideal_gain(load), "max_sample_error_v": error,
                             "max_gain_error_db": actual["measurement"]["errors"]["max_gain_db"],
                             "max_phase_error_deg": actual["measurement"]["errors"]["max_phase_deg"],
                             "kernel_sha256": kernel})
    return {"scope": "complete native source graph, nominal ideal loaded simulation; hardware not run",
            "xml_sha256": report["source_sha256"], "components": 5,
            "contacts": len(report["contacts"]), "connected_nets": 4, "explicit_no_connects": 2, "runs": rows}


def qualify_original(path):
    original = Path(path).read_bytes()
    digest = sha256(original).hexdigest()
    if digest != LEN_POPP_SOURCE["sha256"]:
        raise ValueError("Native schematic does not match the pinned source bytes.")
    receipt = qualify_xml(export_xml(original))
    return {"native_sha256": digest, **receipt}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path, help="Exact original native schematic")
    args = parser.parse_args()
    print(json.dumps(qualify_original(args.source), indent=2, allow_nan=False))
