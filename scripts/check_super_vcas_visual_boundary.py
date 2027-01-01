"""Manual numbered vector schematic review, bound to original VCAs BOM and primary pin table."""
import argparse
import csv
import io
import json
import sys
from hashlib import sha256
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.check_super_vcas_intake import pinned, HASHES
from scripts.check_super_svfs_v2164 import DOC_SHA, page, parse_pin_table

PDF = "VCAs_REV2_SCHEMATIC.pdf"
BOM = "jlcpcb/VCAS_2022_REV2_JLCBOM.csv"
# Page 1: visually labelled root devices. Unprinted resistor references
# remain unknown; the page 2 template is not assigned a physical suffix.
ROOT_OPAMPS = {"U1.1": [2, 3, 1], "U1.2": [6, 5, 7],
               "U3.1": [13, 12, 14], "U3.2": [9, 10, 8],
               "U3.3": [6, 5, 7], "U3.4": [2, 3, 1]}
# Input current, control voltage, output current in printed pin order.
TEMPLATE_VCA = {"U5.1": ["C", 10, 11, 12], "U5.2": ["D", 15, 14, 13],
                "U5.4": ["B", 7, 6, 5], "U5.3": ["A", 2, 3, 4]}
MIX = [["top.LNORM", "U3.1", "top.RMIX"],
       ["top.RNORM", "U3.2", "bottom.LMIX"],
       ["bottom.LNORM", "U3.3", "bottom.RMIX"]]

def bom_rows(data):
    out = {}
    for row in csv.DictReader(io.StringIO(data.decode("utf-8-sig"))):
        for ref in row["Designator"].split(","):
            ref = ref.strip()
            if ref in out or not ref:
                raise ValueError("Duplicate or empty BOM reference")
            out[ref] = row["Comment"]
    return out

def compare(data, pins):
    rows = bom_rows(data)
    expected = {"R1": "1kΩ 1% 0603", "R4": "10kΩ 1% 0603",
                "R5": "10kΩ 1% 0603", "D2": "CJ431", "U1": "TL072D", "U3": "TL074PW"}
    for suffix in (1, 2):
        for ref, value in {"D5": "DNP", "D9": "DNP", "U5": "V2164",
                           "R18": "510Ω 1% 0603", "R28": "510Ω 1% 0603",
                           "R34": "510Ω 1% 0603", "R44": "510Ω 1% 0603",
                           "C12": "560p 0603", "C14": "560p 0603",
                           "C18": "560p 0603", "C20": "560p 0603"}.items():
            expected[f"{ref}_{suffix}"] = value
    if any(rows.get(k) != v for k, v in expected.items()):
        raise ValueError("Original visual/BOM comparison evidence changed")
    for label, i, c, o in TEMPLATE_VCA.values():
        channel = "ABCD".index(label) + 1
        if [pins[i], pins[c], pins[o]] != [f"IIN{channel}", f"VC{channel}", f"IOUT{channel}"]:
            raise ValueError("V2164 visual pin role differs")
    if {n: pins[n] for n in (1, 8, 9, 16)} != {1:"MODE",8:"GND",9:"V-",16:"V+"}:
        raise ValueError("V2164 visual supply pin differs")
    return {
        "scope": "manual_partial_visual_review_not_native_netlist",
        "source_sha256": {k: HASHES[k] for k in (PDF, BOM)},
        "manufacturer_pin_table_sha256": DOC_SHA,
        "root_R1_PDF_ohm": 2000, "root_R1_BOM_ohm": 1000,
        "R1_installed_value": None,
        "root_reference_divider_PDF_ohm": {"R4": 10000, "R5": 10000},
        "root_opamp_pins_minus_plus_output": ROOT_OPAMPS,
        "root_mixer_paths": MIX, "root_mixer_visible_input_feedback_output_ohm": [100000, 100000, 30000],
        "root_visually_unconnected_ports": ["top.LMIX", "bottom.RNORM"],
        "template_vca_unit_channel_input_control_output": TEMPLATE_VCA,
        "template_vca_visible_pin_roles_match_candidate_family": 16,
        "template_vca_visible_MODE_unconnected": True,
        "template_output_jack_symbol_pins_tip_normal_ground": [2, 1, 3],
        "template_LMIX_and_RMIX_nodes": "TIA inverting input",
        "template_visible_DNP_symbols": ["D5", "D9"],
        "BOM_DNP_instances": [f"{r}_{s}" for r in ("D5", "D9") for s in (1, 2)],
        "template_physical_suffix_mapping": None,
        "manufacturer_or_orderable_suffix_qualified": False,
        "native_pin_or_copper_correspondence_qualified": False,
        "whole_circuit_DSP_qualified": False, "physical_fidelity": "not_run",
    }

def measure(directory, doc):
    files = pinned(directory)
    if doc.is_symlink() or not doc.is_file() or sha256(doc.read_bytes()).hexdigest() != DOC_SHA:
        raise ValueError("Exact manufacturer PDF differs")
    pins = parse_pin_table(page(doc, 2, 2))
    result = compare(files[BOM], pins)
    negatives = []
    for name, data, roles in (
        ("silently_correct_R1", files[BOM].replace("1kΩ 1% 0603".encode(), "2kΩ 1% 0603".encode()), pins),
        ("populate_DNP", files[BOM].replace(b"DNP,", b"1N4148WS,"), pins),
        ("swap_VCA_input_output", files[BOM], {**pins, 10: pins[12], 12: pins[10]}),
    ):
        try:
            compare(data, roles)
        except ValueError as e:
            negatives.append({"control":name,"reason":str(e)})
        else:
            raise ValueError("Visual control escaped: " + name)
    result["negative_controls"] = negatives
    return result

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--directory", type=Path, required=True)
    p.add_argument("--datasheet", type=Path, required=True)
    a = p.parse_args()
    print(json.dumps(measure(a.directory, a.datasheet), sort_keys=True, separators=(",", ":"), allow_nan=False))
