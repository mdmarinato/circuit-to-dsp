"""Audit explicitly supplied LTspice symbol definitions; never resolve a dependency."""

from hashlib import sha256
import re

from .ltspice_asc_inventory import _decode

PIN = re.compile(r"PIN (-?\d{1,7}) (-?\d{1,7}) [A-Za-z]+ \d{1,3}", re.ASCII)
SHAPE = {"LINE", "RECTANGLE", "CIRCLE", "ARC", "WINDOW", "TEXT"}


def inventory_symbol(raw):
    rows, encoding = _decode(raw)
    if (not 2 <= len(rows) <= 1000 or rows[0] != "Version 4"
            or rows[1] not in ("SymbolType CELL", "SymbolType BLOCK")):
        raise ValueError("Expected a bounded LTspice Version 4 symbol definition.")
    pins, attributes, active = [], {}, None
    for number, row in enumerate(rows[2:], 3):
        if not row.strip():
            continue
        fields = row.split(maxsplit=2)
        tag = fields[0]
        if tag == "PIN":
            pin = PIN.fullmatch(row)
            if not pin:
                raise ValueError(f"Malformed symbol pin at line {number}.")
            active = {"position": [int(pin[1]), int(pin[2])], "line": number, "attributes": {}}
            pins.append(active)
        elif tag in {"PINATTR", "SYMATTR"}:
            if len(fields) != 3 or (tag == "PINATTR" and active is None):
                raise ValueError(f"Unbound or malformed symbol attribute at line {number}.")
            target = attributes if tag == "SYMATTR" else active["attributes"]
            key = fields[1].lower()
            if key in target:
                raise ValueError(f"Duplicate symbol attribute at line {number}.")
            target[key] = fields[2]
            if tag == "SYMATTR":
                active = None
        elif tag in SHAPE:
            active = None
        else:
            raise ValueError(f"Unsupported symbol record at line {number}.")
    ordered, seen = [], set()
    for pin in pins:
        attrs = pin["attributes"]
        order, label = attrs.get("spiceorder", ""), attrs.get("pinname")
        if not re.fullmatch(r"[1-9]\d{0,2}", order, re.ASCII):
            raise ValueError("Each declared pin must have a positive SpiceOrder.")
        order = int(order)
        if order in seen:
            raise ValueError("Duplicate SpiceOrder in symbol definition.")
        seen.add(order)
        ordered.append({"order": order, "label": label, "line": pin["line"], "position": pin["position"]})
    if seen != set(range(1, len(ordered) + 1)):
        raise ValueError("Symbol SpiceOrder is not a contiguous sequence starting at one.")
    return {
        "sha256": sha256(raw).hexdigest(),
        "encoding": encoding,
        "symbol_type": rows[1].split()[1],
        "pin_count": len(ordered),
        "pins_in_spice_order": sorted(ordered, key=lambda p: p["order"]),
        "prefix_default": attributes.get("prefix"),
        "value_default": attributes.get("value"),
        "value2_default": attributes.get("value2"),
        "spice_model_attribute_present": "spicemodel" in attributes,
        "spice_model_attribute_looks_like_file": attributes.get("spicemodel", "").lower().endswith(
            (".sub", ".lib", ".cir", ".model")
        ),
    }


def compare_symbols(drawing, supplied):
    """Join explicit drawing-name-to-bytes mappings; do not search the filesystem."""
    result = {}
    for name, raw in supplied.items():
        if name not in drawing["symbol_counts"]:
            raise ValueError(f"Supplied symbol name does not occur in the drawing: {name!r}")
        symbol = inventory_symbol(raw)
        instances = [x for x in drawing["explicit_x_instances"] if x["symbol"] == name]
        candidates = {n for x in instances for n in x["unique_name_matches"]}
        arity = {x["name"]: {
            "declaration_line": x["line"], "declared_port_count": x["declared_port_count"],
            "pin_count_matches": x["declared_port_count"] == symbol["pin_count"],
        } for x in drawing["embedded_subcircuit_declarations"] if x["name"].casefold() in candidates}
        result[name] = {**symbol, "drawing_instances": drawing["symbol_counts"][name],
                        "explicit_x_instances": len(instances), "embedded_name_arity": arity}
    return {
        "supplied": result,
        "unexamined_symbol_instances": drawing["symbol_instances"] - sum(x["drawing_instances"] for x in result.values()),
        "symbol_evidence_is_metadata_only": True,
        "pin_connectivity_verified": False,
        "model_binding_verified": False,
    }
