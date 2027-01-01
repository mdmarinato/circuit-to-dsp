"""Manual page 2 contact review. Node names are descriptive, not CAD identifiers."""
from collections import Counter
import json
from pathlib import Path

from scripts.check_bmc076_intake import CHIPS

TL = ("cmp0", "ref", "CIN", "vp", "IN1", "ref", "cmp1", "cmp2", "ref", "IN2",
      "vn", "IN3", "ref", "cmp3")
CMOS = ("logic0", "logic1", "q1", "q3", "logic0", "logic3", "gnd", "logic0",
        "logic2", "q2", "visible_stub", "gnd", "gnd", "vp")
HEADER = ("raw_vn",)*2 + ("gnd",)*6 + ("raw_vp",)*2


def visible():
    resistors = [(10, "raw_vp", "vp"), (10, "raw_vn", "vn"),
                 (100000, "vp", "ref"), (1000, "ref", "gnd")]
    diodes, jacks = [], {}
    for i, jack in enumerate(("CIN", "IN1", "IN2", "IN3")):
        jacks[jack] = {"T": jack, "S": "gnd", "W": "visible_stub"}
        diodes.append(("1N4148", f"cmp{i}", f"logic{i}"))
        resistors.extend([(100000, jack, "gnd"), (100000, f"logic{i}", "gnd")])
    for i in range(1, 4):
        q, jack, led = f"q{i}", f"OU{i}", f"led{i}"
        jacks[jack] = {"T": jack, "S": "gnd", "W": "overlaps_shunt_symbol_unresolved"}
        diodes.append(("LED", led, "gnd"))
        resistors.extend([(1000, q, led), (2700, q, jack), (2200, jack, "gnd")])
    difference = Counter({10: 2, 1000: 5, 2200: 3, 2700: 3, 100000: 9})
    difference.subtract(r[0] for r in resistors)
    if {k: v for k, v in difference.items() if v} != {1000: 1}:
        raise ValueError("Original BOM discrepancy changed")
    return {"TL074": TL, "4081N": CMOS, "X1": HEADER, "resistors": resistors,
            "capacitors": [(1e-5, "vp", "gnd"), (1e-5, "gnd", "vn"), (1e-8, "vn", "gnd"),
                           (1e-8, "vp", "gnd"), (1e-8, "vp", "gnd")],
            "anode_to_cathode": diodes, "jacks": jacks, "unplaced_BOM_1k": difference[1000],
            "native_graph_verified": False, "ground_fill_shown": False}
