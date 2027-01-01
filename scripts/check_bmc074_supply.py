"""Original BMC074 controls on shared filtered rails, static virtual grounds only."""
from hashlib import sha256
from itertools import product
from pathlib import Path
import argparse
import json
import subprocess

from scripts.check_bmc069_tl074_pins import PINS
from scripts.check_bmc076_dc import compare

AUDIT = Path(__file__).resolve().parents[1]/"database/circuits/bmc074-positive/source-audit.json"
PADS = {"IN1": "input_1", "-1": "negative_1", "+1": "positive_1",
        "IN2": "input_2", "-2": "negative_2", "+2": "positive_2"}


def review(pdf):
    record = json.loads(AUDIT.read_text())
    if pdf.is_symlink() or not pdf.is_file() or sha256(pdf.read_bytes()).hexdigest() != record["source"]["sha256"]:
        raise ValueError("Different BMC074 revision")
    text = " ".join(subprocess.check_output(["pdftotext", "-layout", pdf, "-"], text=True).split())
    for pad, role in PADS.items():
        name, channel = role.split("_")
        label = name + (" output" if name != "input" else "")
        line = f"{pad} → Tip of channel {channel}'s {label} jack"
        if line.lower() not in text.replace("– Tip", "→ Tip").lower():
            raise ValueError(f"Missing wiring for {pad}")
    for phrase in ("+/-12V or +/-15V", "0V → The sleeve of any jack", "first wire all sleeves together"):
        if phrase not in text:
            raise ValueError(phrase)
    return contacts(record["visible_amplifier_pins"])


def contacts(pins):
    for number, role in PINS.items():
        if role.startswith("VCC"):
            expected = ("positive" if number == 4 else "negative")+"_rail_after_feed"
        elif role.endswith("+"):
            expected = "ground"
        else:
            channel = 1 if number <= 7 else 2
            first = role[0] in "14"
            if role.endswith("OUT"):
                part = ("negative" if first else "positive")+"_before_1k"
            else:
                part = "input_offset_sum" if first else "second_inverting_sum"
            expected = f"channel_{channel}_{part}"
        if pins[str(number)] != expected:
            raise ValueError("TL074 role differs")
    return {"tips": PADS, "sleeve_pad": "0V", "assembled_wiring_verified": False,
            "fitted_power_connector": None, "visible_pins": pins}


def offsets(rail, q1, q2):
    """Nodal reference for two loaded 100k offset tracks and two 10 ohm feeds."""
    import numpy as np
    if rail not in (12, 15) or not all(0 <= q <= 1 for q in (q1, q2)):
        raise ValueError("Unsupported rails or pot")
    matrix = np.diag([.1, .1, 1e-5, 1e-5])
    for i, q in enumerate((q1, q2), 2):
        for j, ohms in enumerate((147000-100000*q, 47000+100000*q)):
            matrix[i, i] += 1/ohms
            matrix[j, j] += 1/ohms
            matrix[i, j] = matrix[j, i] = -1/ohms
    return np.linalg.solve(matrix, [rail/10, -rail/10, 0, 0]).tolist()


def sweep():
    cases, shifts = [], []
    positions = (0, .25, .5, .75, 1)
    for rail, q1, q2 in product((12, 15), positions, positions):
        values = offsets(rail, q1, q2)
        shifts.append(abs(values[2]-offsets(rail, q1, .5)[2]))
        deck = [f"V@p @rp 0 {rail}", f"V@m @rm 0 -{rail}", "R@p @rp @p 10", "R@m @rm @m 10"]
        for i, q in enumerate((q1, q2)):
            deck.extend([f"R@p{i} @p @top{i} 47k", f"R@m{i} @m @bot{i} 47k",
                         f"R@sum{i} @w{i} 0 100k"])
            for name, fraction in (("top", 1-q), ("bot", q)):
                component = "R" if fraction else "V"
                deck.append(f"{component}@{name}{i} @{name}{i} @w{i} {fraction*100000}")
        cases.append((deck, dict(zip(("p", "m", "w0", "w1"), values, strict=True))))
    return {**compare(cases), "max_shift_from_other_control_v": max(shifts),
            "amplifier_supply_current_known": False}


def headroom():
    rows = []
    for rail in (12, 15):
        unavailable = 0
        peak = 0.
        count = 0
        for p, q1, q2, x in product((0., .5, 1.), (0., .5, 1.), (0., .5, 1.), (-5, 0, 5)):
            vp, vn, offset, _ = offsets(rail, q1, q2)
            negative = -100000*p*x/(47000+100000*p*(1-p))-offset
            for output in (negative, -negative):
                count += 1
                peak = max(peak, abs(output))
                unavailable += not vn <= output <= vp
        rows.append({"rail_magnitude_v": rail, "signed_demands": count, "peak_abs_v": peak,
                     "outside_filtered_rails": unavailable, "inside_rails_verified_as_linear": False})
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("pdf", type=Path)
    print(json.dumps({"source": review(parser.parse_args().pdf), "sweep": sweep(),
                      "channel_1_demand": headroom(), "physical_qualified": False}, indent=2))
