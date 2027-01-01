"""Original BMC074 controls on shared filtered rails, static virtual grounds only."""
from hashlib import sha256
from itertools import product
from pathlib import Path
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
