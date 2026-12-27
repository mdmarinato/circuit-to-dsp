"""Audit an XML/SPICE pair of flat literal KiCad passive exports. Never simulate."""

import argparse
from collections import Counter, defaultdict
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
import re

from circuit2dsp.circuit_graph import canonical_scientific_value
from circuit2vult.kicad import read_kicad

MAX_BYTES = 65536
REF = re.compile(r"[RCL][0-9]{1,9}", re.I)
NODE = re.compile(r"[/a-z0-9_()+.\-]{1,128}", re.I | re.ASCII)
VALUE = re.compile(r"([0-9]+(?:\.[0-9]*)?|\.[0-9]+)(meg|[gkmunp])?", re.I)
POWERS = {"": 0, "g": 9, "meg": 6, "k": 3, "m": -3, "u": -6, "n": -9, "p": -12}
ROLES = {"IN": "IN", "/IN": "IN", "OUT": "OUT", "/OUT": "OUT",
         "GND": "GND", "/GND": "GND", "0": "GND", "/0": "GND"}


def literal(token):
    if len(token) > 32:
        raise ValueError("Overlong passive value.")
    match = VALUE.fullmatch(canonical_scientific_value(token) or token)
    if not match:
        raise ValueError("Expected a bounded literal passive SPICE value.")
    t = Decimal(match[1]).as_tuple()
    n = Decimal((t.sign, t.digits, t.exponent + POWERS[(match[2] or "").lower()]))
    if not Decimal("1e-18") <= n <= Decimal("1e12"):
        raise ValueError("Passive value outside the audit range.")
    return n


def spice_parts(data):
    # Strict grammar rather than projecting any directive or untyped device.
    if not 0 < len(data) <= MAX_BYTES:
        raise ValueError("SPICE file outside size bound.")
    if any(byte not in (9, 10, 13) and not 32 <= byte <= 126 for byte in data):
        raise ValueError("Invalid character in SPICE input.")
    rows = data.decode("ascii").splitlines()
    if len(rows) > 256 or any(len(row) > 512 for row in rows):
        raise ValueError("Invalid SPICE row or line count.")
    lines = [(n, row.strip()) for n, row in enumerate(rows, 1)
             if row.strip() and not row.lstrip().startswith("*")]
    if (len(lines) < 3 or lines[0][1] != ".title KiCad schematic"
            or lines[-1][1].lower() != ".end"):
        raise ValueError("Expected an official-style KiCad title and final .end.")
    parts = {}
    for n, row in lines[1:-1]:
        fields = row.split()
        if (len(fields) != 4 or not REF.fullmatch(fields[0])
                or not all(NODE.fullmatch(net) for net in fields[1:3])):
            raise ValueError(f"Unrecognized passive-only SPICE row on line {n}.")
        ref, a, b, val = fields
        ref = ref.upper()
        if ref in parts or a.upper() == b.upper():
            raise ValueError(f"Duplicate component or collapsed endpoints on line {n}.")
        parts[ref] = (literal(val), (a, b))
    return parts


def xml_parts(data):
    if not 0 < len(data) <= MAX_BYTES:
        raise ValueError("XML file outside size bound.")
    result = {}
    for part in read_kicad(data)["components"]:
        origin = part["origin"]
        ref = origin["reference"]
        if not REF.fullmatch(ref) or part["kind"] not in {"r", "c", "l"}:
            raise ValueError("This audit only handles literal two-terminal passives.")
        result[ref] = (literal(part["literal"]), tuple(origin["pin_nets"][k] for k in ("1", "2")))
    return result


def incidence(parts):
    nets = defaultdict(list)
    labels = {}
    roles = {}
    for ref, (_, endpoints) in parts.items():
        canonical = []
        for net in endpoints:
            key = net.upper()
            if labels.setdefault(key, net) != net:
                raise ValueError("Ambiguous case-folded net spelling.")
            role = ROLES.get(key)
            if role is not None and roles.setdefault(role, key) != key:
                raise ValueError(f"Multiple spellings claim the {role} role.")
            canonical.append(key)
            nets[key].append(ref)
        if canonical[0] == canonical[1]:
            raise ValueError("Collapsed passive endpoints.")
    signatures = defaultdict(list)
    for key, refs in nets.items():
        signatures[(ROLES.get(key, ""), tuple(sorted(refs)))].append(labels[key])
    return signatures


def compare(xml, spice):
    x, s = xml_parts(xml), spice_parts(spice)
    xnets, snets = incidence(x), incidence(s)
    xml_only, spice_only = sorted(x.keys() - s.keys()), sorted(s.keys() - x.keys())
    values = [{"reference": ref, "xml": str(x[ref][0]),
               "spice": str(s[ref][0])}
              for ref in sorted(x.keys() & s.keys()) if x[ref][0] != s[ref][0]]
    x_count = Counter({key: len(names) for key, names in xnets.items()})
    s_count = Counter({key: len(names) for key, names in snets.items()})
    net_differences = []
    for side, own, other in (("xml", x_count, s_count), ("spice", s_count, x_count)):
        for (role, contacts), occurrences in sorted((own - other).items()):
            net_differences.append({"side": side, "role": role or None,
                                    "contacts": contacts, "excess_count": occurrences})
    aliases = [{"xml_net": xnets[k][0], "spice_net": snets[k][0]}
               for k in sorted(xnets.keys() & snets.keys())
               if len(xnets[k]) == len(snets[k]) == 1 and xnets[k] != snets[k]]
    ambiguous = any(len(names) > 1 for nets in (xnets, snets) for names in nets.values())
    status = ("different" if xml_only or spice_only or values or net_differences else
              "ambiguous" if ambiguous else "matched")
    return {"schema": "kicad-passive-pair-1", "scope": "literal passive values and pin incidence only",
            "status": status, "xml_sha256": sha256(xml).hexdigest(),
            "spice_sha256": sha256(spice).hexdigest(), "xml_only": xml_only,
            "spice_only": spice_only, "value_differences": values,
            "net_incidence_differences": net_differences,
            "unique_net_spelling_pairs": aliases, "ambiguous_net_incidence": ambiguous}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("xml", type=Path)
    parser.add_argument("spice", type=Path)
    args = parser.parse_args()
    try:
        with args.xml.open("rb") as x, args.spice.open("rb") as s:
            report = compare(x.read(MAX_BYTES + 1), s.read(MAX_BYTES + 1))
    except (ValueError, OSError) as exc:
        print(json.dumps({"status": "unsupported", "reason": str(exc)}))
        return 2
    print(json.dumps(report, indent=2))
    return 0 if report["status"] == "matched" else 1


if __name__ == "__main__":
    raise SystemExit(main())
