"""Compare explicit EasyEDA schematic header paths with pinned PCB pad declarations."""

import argparse
from collections import defaultdict
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
import re

from scripts.check_easyeda_stack_headers import MAX_BYTES, PINS, PROFILES, SOURCE, check as check_pcb, unique_object

SCHEMATICS = {
    "tom-yum": ("7b482c277f3d81276e5450a9653bf0877f849c7a226c645dcd5fa3fb43b53252",
                "1948a39a6d38f0e673098f4f61b513215056a0850a77c5fd0a794513bf75a2c5"),
    "kra-pao": ("0464bce089ddd0efdda0b3dbbc93934012815ac11c1029a307fa3cc74cf4f151",
                "c8458d75584c7f87c4bd5829698af6a33c7fb3c06763e6e31c616b3e87e76879"),
}
CASE_ALIASES = {"+12v": "+12V", "-12v": "-12V"}


def point(fields):
    if len(fields) != 2 or not all(re.fullmatch(r"-?\d{1,7}(?:\.\d{1,8})?", s) for s in fields):
        raise ValueError("Invalid schematic coordinate.")
    return tuple(map(Decimal, fields))


def shapes(raw):
    if not 0 < len(raw) <= MAX_BYTES:
        raise ValueError("Use a bounded EasyEDA Std schematic member.")
    data = json.loads(raw, object_pairs_hook=unique_object)
    sheets = data.get("schematics") if isinstance(data, dict) else None
    if not isinstance(sheets, list) or len(sheets) != 1 or not isinstance(sheets[0], dict):
        raise ValueError("Expected one explicitly supplied schematic sheet.")
    sheet = sheets[0].get("dataStr")
    rows = sheet.get("shape") if isinstance(sheet, dict) else None
    if not isinstance(rows, list) or not all(isinstance(r, str) for r in rows):
        raise ValueError("Expected literal schematic shapes.")
    return rows


def pin_points(rows, ref, label):
    selected = []
    for row in rows:
        if not row.startswith("LIB~"):
            continue
        objects = [obj.split("^^") for obj in row.split("#@$")[1:]]
        fields = [obj[0].split("~") for obj in objects]
        names = [(f[1], f[12]) for f in fields if len(f) > 12 and f[0] == "T"]
        if ("P", ref) in names:
            if [value for kind, value in names if kind == "P"] != [ref] or [
                value for kind, value in names if kind == "N"
            ] != [label]:
                raise ValueError("Unexpected schematic header label.")
            selected.append(objects)
    if len(selected) != 1:
        raise ValueError("Expected exactly one schematic symbol for each header.")
    pins = {}
    for obj in selected[0]:
        f = obj[0].split("~")
        if f[0] != "P":
            continue
        if len(f) < 7 or len(obj) < 2 or f[3] not in tuple(map(str, PINS)):
            raise ValueError("Unexpected schematic pin.")
        number = int(f[3])
        xy = point(f[4:6])
        if xy != point(obj[1].split("~")) or number in pins or xy in pins.values():
            raise ValueError("Ambiguous schematic pin anchor or number.")
        pins[number] = xy
    if set(pins) != set(PINS):
        raise ValueError("Expected ten numbered schematic pins.")
    return pins


def wire_paths(rows, *, with_junctions=True):
    graph, flags = defaultdict(set), defaultdict(list)
    junctions = {point(r.split("~")[1:3]) for r in rows if r.startswith("J~")} if with_junctions else set()
    for row in rows:
        if row.startswith("W~"):
            values = row.split("~")[1].split()
            if len(values) < 4 or len(values) % 2:
                raise ValueError("Malformed schematic wire.")
            vertices = [point(values[i:i+2]) for i in range(0, len(values), 2)]
            for a, b in zip(vertices, vertices[1:]):
                if a == b:
                    continue
                # Only a literal junction can attach to the interior of this segment.
                interior = {p for p in junctions if
                            (a[0] == p[0] == b[0] and min(a[1], b[1]) < p[1] < max(a[1], b[1])) or
                            (a[1] == p[1] == b[1] and min(a[0], b[0]) < p[0] < max(a[0], b[0]))}
                chain = sorted({a, b, *interior})
                for u, v in zip(chain, chain[1:]):
                    graph[u].add(v)
                    graph[v].add(u)
        elif row.startswith("F~"):
            blocks = row.split("^^")
            meta = blocks[0].split("~")
            if len(blocks) < 3 or len(meta) < 5:
                raise ValueError("Malformed schematic flag.")
            at = point(blocks[1].split("~"))
            if at != point(meta[2:4]):
                raise ValueError("Ambiguous schematic flag anchor.")
            flags[at].append((meta[1], blocks[2].split("~")[0]))
    return graph, flags


def labels_for(graph, flags, anchor):
    touched, todo = set(), [anchor]
    while todo:
        p = todo.pop()
        if p not in touched:
            touched.add(p)
            todo.extend(graph.get(p, set()) - touched)
    labels = set()
    for p in touched:
        for kind, label in flags.get(p, ()):
            if kind not in {"part_netLabel_netPort", "part_netLabel_gnD"} or not re.fullmatch(
                r"[A-Za-z0-9+_-]{1,32}", label
            ):
                raise ValueError("Unsupported flag on a selected schematic path.")
            labels.add(label)
    if len(labels) > 1:
        raise ValueError("Conflicting flags on one schematic path.")
    return next(iter(labels), None)


def check(profile, control_sch, main_sch, control_pcb, main_pcb):
    digests = tuple(sha256(raw).hexdigest() for raw in (control_sch, main_sch))
    if digests != SCHEMATICS[profile]:
        raise ValueError("Use the exact pinned schematic members in control-then-main order.")
    board_meta = check_pcb(profile, control_pcb, main_pcb)
    results = []
    for side, raw in (("control", control_sch), ("main", main_sch)):
        rows = shapes(raw)
        graph, flags = wire_paths(rows)
        no_junctions, _ = wire_paths(rows, with_junctions=False)
        for pair in board_meta["header_pairs"]:
            ref, label = (pair[side][key] for key in ("ref", "name"))
            pins = pin_points(rows, ref, label)
            records = []
            for row in pair["same_number"]["pad_pairs"]:
                expected = row[side + "_net"]
                n = row[side + "_pin"]
                actual = labels_for(graph, flags, pins[n])
                unjoined = labels_for(no_junctions, flags, pins[n])
                records.append({"pin": n, "schematic_flag": actual, "pcb_net": expected,
                                "matches": CASE_ALIASES.get(actual, actual) == expected,
                                "flag_without_junctions": unjoined})
            results.append({"side": side, "ref": ref, "name": label, "pins": records})
    return {"scope": "local header paths to explicit schematic flags, not an EDA netlist",
            "upstream_commit": SOURCE, "profile": profile, "schematic_sha256": dict(zip(("control", "main"), digests)),
            "pcb_sha256": board_meta["pcb_sha256"], "header_reports": results,
            "connectivity_verified": False, "physical_orientation_verified": False, "export_ready": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", choices=PROFILES)
    for name in ("control_schematic", "main_schematic", "control_pcb", "main_pcb"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    try:
        data = []
        for path in (args.control_schematic, args.main_schematic, args.control_pcb, args.main_pcb):
            with path.open("rb") as stream:
                data.append(stream.read(MAX_BYTES + 1))
        result = check(args.profile, *data)
        print(json.dumps(result, indent=2))
        return 0 if all(pin["matches"] for h in result["header_reports"] for pin in h["pins"]) else 1
    except (ValueError, OSError) as exc:
        parser.exit(2, f"{exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
