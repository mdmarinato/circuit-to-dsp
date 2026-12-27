"""Compare declared header pads of the pinned EasyEDA stacks without creating nets."""

import argparse
from decimal import Decimal, InvalidOperation
from hashlib import sha256
import json
from pathlib import Path
import re

SOURCE = "46ea69ccd0693afc4483a81c83f1c7e80c044a32"
PINS = tuple(range(1, 11))
MAX_BYTES = 2_000_000
# Layout-coordinate threshold, not a mechanical tolerance.
MAX_LAYOUT_DELTA = Decimal("0.002")
PROFILES = {
    "tom-yum": {
        "sha": ("3c56c845e55df24752ea959e09e75bc651b6b45f6057883e600a98763e1dc820",
                "f9ae5c63ba7422b057a6dc13c871213155fd019ebf5b050652cfbc80f2179ccd"),
        "pairs": (("J2", "CTRLTOP", "H1", "MAINTOP"), ("J3", "CTRLBOTTOM", "H2", "MAINBOTTOM")),
        "signals": {"CTRLOSC": "MAINOSC", "CTRLSAW": "MAINSAW", "CTRLSINE": "MAINSINE",
                    "CTRLTRI": "MAINTRI", "CTRLSQR": "MAINSQR", "CTRLPWM": "MAINPWM"},
    },
    "kra-pao": {
        "sha": ("98ad6f3d6a3b7a95ad15f8e159ce9d13cadbdf8b5e4b0520540cf911432ec173",
                "5ae699cfc1281727d52203b4a2b8b834e71fe0ee6ee3f4b62ed39c71bc1a6759"),
        "pairs": (("J1", "CTRLTOP", "J1", "CTRLTOP"), ("J2", "CTRLBOTTOM", "J2", "CTRLBOTTOM")),
        "signals": {name: name for name in ("VCF1", "VCA3", "VCAOUT", "CVIN7", "AUDIOIN1", "CVIN6")},
    },
}


def unique_object(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError("Duplicate EasyEDA JSON key.")
        result[key] = value
    return result


def pcb(raw):
    if not 0 < len(raw) <= MAX_BYTES:
        raise ValueError("Use one bounded EasyEDA Std PCB JSON member.")
    data = json.loads(raw, object_pairs_hook=unique_object)
    if (not isinstance(data, dict) or not isinstance(data.get("head"), dict)
            or data["head"].get("docType") != "3" or not isinstance(data.get("shape"), list)
            or not all(isinstance(shape, str) for shape in data["shape"])):
        raise ValueError("Use EasyEDA Std PCB JSON with literal top-level shapes.")
    return data["shape"]


def header(shapes, ref, name, sex):
    match = []
    for shape in shapes:
        if not shape.startswith("LIB~"):
            continue
        first, *objects = shape.split("#@$")
        rows = [row.split("~") for row in objects]
        prefixes = [row[10] for row in rows if len(row) > 10 and row[:2] == ["TEXT", "P"]]
        if ref in prefixes:
            labels = [row[10] for row in rows if len(row) > 10 and row[:2] == ["TEXT", "N"]]
            if prefixes != [ref] or labels != [name]:
                raise ValueError("Ambiguous or unexpected stack-header label.")
            match.append((first, rows))
    if len(match) != 1:
        raise ValueError("Expected one explicit stack-header footprint.")
    first, rows = match[0]
    fields = first.split("~")
    if len(fields) <= 3:
        raise ValueError("Missing footprint attributes.")
    attributes = fields[3].split("`")
    if len(attributes) % 2 and attributes[-1] == "":
        attributes.pop()  # A single trailing delimiter is present in the pinned boards.
    if len(attributes) % 2 or "" in attributes[::2]:
        raise ValueError("Malformed footprint attributes.")
    attrs = unique_object(zip(attributes[::2], attributes[1::2], strict=True))
    if attrs.get("package") != f"HDR-{sex}-2.54_1X10":
        raise ValueError("Unexpected stack-header package.")
    pads = {}
    for row in rows:
        if row[0] != "PAD":
            continue
        if (len(row) < 10 or row[6] != "11" or row[8] not in tuple(map(str, PINS))
                or any(not re.fullmatch(r"-?\d{1,7}(?:\.\d{1,8})?", row[i]) for i in (2, 3, 9))
                or not re.fullmatch(r"[A-Z0-9+_-]{1,32}", row[7])):
            raise ValueError("Unexpected or unlabelled through-hole pad.")
        pin = int(row[8])
        if pin in pads or Decimal(row[9]) <= 0:
            raise ValueError("Duplicate pad number or missing hole.")
        pads[pin] = {"net": row[7], "xy": (Decimal(row[2]), Decimal(row[3]))}
    if set(pads) != set(PINS):
        raise ValueError("Expected exactly ten numbered pads.")
    xy = [pads[i]["xy"] for i in PINS]
    pitch = xy[1][0] - xy[0][0]
    if abs(pitch) != 10 or any(x != xy[0][0] + i * pitch or y != xy[0][1]
                               for i, (x, y) in enumerate(xy)):
        raise ValueError("Unexpected literal row geometry.")
    return {"ref": ref, "name": name, "package": attrs["package"],
            "supplier_part": attrs.get("BOM_Supplier Part"), "pads": pads}


def compare_pair(control, main, aliases, *, reverse=False):
    readings = []
    for number in PINS:
        other = 11 - number if reverse else number
        c, m = control["pads"][number], main["pads"][other]
        expected = aliases.get(c["net"])
        if expected is None:
            raise ValueError("An explicit control-to-main net alias is missing.")
        matched = m["net"] == expected
        delta = max(abs(a-b) for a, b in zip(c["xy"], m["xy"], strict=True))
        readings.append({"control_pin": number, "main_pin": other, "control_net": c["net"],
                         "main_net": m["net"], "alias_matches": matched,
                         "max_layout_coordinate_delta": str(delta)})
    return {"pad_pairs": readings,
            "net_mismatches": sum(not r["alias_matches"] for r in readings),
            "coordinate_mismatches": sum(Decimal(r["max_layout_coordinate_delta"]) > MAX_LAYOUT_DELTA
                                         for r in readings)}


def check(profile_id, control_raw, main_raw):
    profile = PROFILES[profile_id]
    hashes = [sha256(raw).hexdigest() for raw in (control_raw, main_raw)]
    if tuple(hashes) != profile["sha"]:
        raise ValueError("Use the exact pinned control and main PCB JSON members, in order.")
    control, main = pcb(control_raw), pcb(main_raw)
    pairs = []
    for c_ref, c_name, m_ref, m_name in profile["pairs"]:
        c = header(control, c_ref, c_name, "M")
        m = header(main, m_ref, m_name, "F")
        rail = "T" if c_name == "CTRLTOP" else "B"
        aliases = {**profile["signals"], "AGND": "GND", rail+"12+": "+12V", rail+"12-": "-12V"}
        straight = compare_pair(c, m, aliases)
        reversed_order = compare_pair(c, m, aliases, reverse=True)
        if straight["net_mismatches"] or straight["coordinate_mismatches"]:
            raise ValueError("The stated same-number pairing disagrees with the PCB records.")
        if (reversed_order["net_mismatches"] < 2 or reversed_order["coordinate_mismatches"] != 10
                or any(row["alias_matches"] for row in reversed_order["pad_pairs"]
                       if row["control_pin"] in (1, 10))):
            raise ValueError("The reversed-order control did not distinguish both supply pads.")
        pairs.append({"control": {k:v for k,v in c.items() if k != "pads"},
                      "main": {k:v for k,v in m.items() if k != "pads"},
                      "supplier_part_same_despite_different_footprint":
                          c["supplier_part"] is not None and c["supplier_part"] == m["supplier_part"],
                      "declared_aliases": aliases, "same_number": straight,
                      "reversed_number_negative_control": reversed_order})
    return {"scope": "literal PCB pad metadata comparison, not a continuity or assembly test",
            "upstream_commit": SOURCE, "profile": profile_id,
            "pcb_sha256": {"control": hashes[0], "main": hashes[1]}, "header_pairs": pairs,
            "layout_coordinate_limit": str(MAX_LAYOUT_DELTA),
            "physical_orientation_verified": False, "connectivity_verified": False,
            "export_ready": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", choices=PROFILES)
    for side in ("control", "main"):
        parser.add_argument(side, type=Path)
    args = parser.parse_args()
    try:
        inputs = []
        for path in (args.control, args.main):
            with path.open("rb") as stream:
                inputs.append(stream.read(MAX_BYTES + 1))
        print(json.dumps(check(args.profile, *inputs), indent=2))
    except (OSError, ValueError, InvalidOperation) as exc:
        parser.exit(2, f"{exc}\n")


if __name__ == "__main__":
    main()
