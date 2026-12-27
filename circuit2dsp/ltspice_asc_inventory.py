"""Inventory LTspice Version 4 drawings without loading symbols or executing SPICE."""

from collections import Counter
from hashlib import sha256
import re

MAX_BYTES = 256 * 1024
MAX_ROWS = 5000
SHEET = re.compile(r"SHEET [1-9]\d{0,4} [1-9]\d{0,6} [1-9]\d{0,6}", re.ASCII)
SYMBOL = re.compile(r"SYMBOL ([\w.\\/ -]{1,100}) (-?\d{1,7}) (-?\d{1,7}) ([RM](?:0|90|180|270))", re.ASCII)
ATTRIBUTE = re.compile(r"SYMATTR ([A-Za-z0-9]{1,32}) (.+)")
DIRECTIVE = re.compile(r"\.([a-z]+)\b(?:\s+(.*))?", re.IGNORECASE | re.ASCII)
IDENTIFIER = re.compile(r"[a-zA-Z_0-9][a-zA-Z_0-9.-]{0,63}", re.ASCII)


def _decode(raw):
    if not 0 < len(raw) <= MAX_BYTES or b"\0" in raw:
        raise ValueError("Expected a bounded text LTspice schematic.")
    try:
        text, encoding = raw.decode("utf-8-sig"), "UTF-8"
    except UnicodeDecodeError:
        try:
            text, encoding = raw.decode("cp1252"), "Windows-1252 fallback"
        except UnicodeDecodeError as exc:
            raise ValueError("Unsupported LTspice text encoding.") from exc
    # splitlines also splits other control characters. Do not let an
    # ambiguous byte create new drawing statements.
    if any(ord(c) < 32 and c not in "\r\n\t" or 127 <= ord(c) < 160 for c in text):
        raise ValueError("Control characters are not valid LTspice inventory input.")
    return text.replace("\r\n", "\n").split("\n"), encoding


def _port_count(words):
    ports = []
    for word in words:
        if word.lower() in {"params:", "param:"} or "=" in word:
            break
        ports.append(word)
    return len(ports)


def inventory(raw):
    lines, encoding = _decode(raw)
    if len(lines) > MAX_ROWS or len(lines) < 3 or lines[0] != "Version 4" or not SHEET.fullmatch(lines[1]):
        raise ValueError("Expected a bounded LTspice Version 4 drawing with a SHEET record.")
    instances, embedded, directives, file_refs = [], [], Counter(), []
    active = None
    for line_number, line in enumerate(lines[2:], 3):
        if not line.strip():
            continue
        tag = line.split(maxsplit=1)[0]
        if tag == "SYMBOL":
            match = SYMBOL.fullmatch(line)
            if match is None:
                raise ValueError(f"Malformed SYMBOL at drawing line {line_number}.")
            active = {"line": line_number, "symbol": match[1], "attributes": {}}
            instances.append(active)
        elif tag == "WINDOW":
            continue
        elif tag == "SYMATTR":
            match = ATTRIBUTE.fullmatch(line)
            if active is None or not match or match[1].lower() in active["attributes"]:
                raise ValueError(f"Unbound, malformed, or duplicate attribute at drawing line {line_number}.")
            active["attributes"][match[1].lower()] = match[2]
        elif tag in {"WIRE", "FLAG", "IOPIN", "LINE", "RECTANGLE", "CIRCLE", "ARC", "BUS", "TEXT"}:
            active = None
            if tag != "TEXT":
                continue
            text_fields = line.split(maxsplit=5)
            if len(text_fields) != 6 or not text_fields[5].startswith(("!", ";")):
                raise ValueError(f"Malformed TEXT at drawing line {line_number}.")
            payload = text_fields[5]
            if not payload.startswith("!"):
                continue
            for ordinal, logical_line in enumerate(payload[1:].split(r"\n"), 1):
                match = DIRECTIVE.fullmatch(logical_line.strip())
                if match is None:
                    continue
                kind = match[1].lower()
                directives[kind] += 1
                if kind in {"inc", "include", "lib"}:
                    # Only disclose that a file reference was seen, never resolve it.
                    file_refs.append({"directive": kind, "line": line_number, "text_line": ordinal})
                if kind == "subckt":
                    name = (match[2] or "").split()
                    if not name or not IDENTIFIER.fullmatch(name[0]):
                        raise ValueError(f"Malformed subcircuit declaration at drawing line {line_number}.")
                    embedded.append({"name": name[0], "line": line_number, "text_line": ordinal,
                                     "declared_port_count": _port_count(name[1:])})
        else:
            raise ValueError(f"Unsupported drawing record at line {line_number}.")
    if not instances:
        raise ValueError("No LTspice symbols are present.")
    definition_counts = Counter(x["name"].casefold() for x in embedded)
    explicit = []
    for item in instances:
        attributes = item["attributes"]
        if attributes.get("prefix", "").strip().upper() != "X":
            continue
        candidates = {key: attributes[key] for key in ("spicemodel", "value", "value2")
                      if key in attributes and IDENTIFIER.fullmatch(attributes[key])}
        matches = sorted({candidate.casefold() for candidate in candidates.values()
                          if definition_counts[candidate.casefold()] == 1})
        ambiguous = sorted({candidate.casefold() for candidate in candidates.values()
                            if definition_counts[candidate.casefold()] > 1})
        explicit.append({"line": item["line"], "symbol": item["symbol"],
                         "instance": attributes.get("instname"), "literal_candidates": candidates,
                         "unique_name_matches": matches, "duplicate_name_matches": ambiguous})
    return {
        "schema": "ltspice-asc-inventory-1",
        "source_sha256": sha256(raw).hexdigest(),
        "encoding": encoding,
        "symbol_instances": len(instances),
        "symbol_counts": dict(sorted(Counter(s["symbol"] for s in instances).items())),
        "explicit_x_instances": explicit,
        "embedded_subcircuit_declarations": embedded,
        "external_file_reference_directives": file_refs,
        "directive_counts": dict(sorted(directives.items())),
        "symbol_definitions_loaded": False,
        "model_libraries_loaded": False,
        "connectivity_verified": False,
        "simulation_executed": False,
        "export_ready": False,
    }


def studio_inspection(raw):
    """Expose a metadata summary without echoing paths, labels or model bodies."""
    drawing = inventory(raw)
    wave_count = drawing["directive_counts"].get("wave", 0)
    wave_notice = "Waveform output commands were not run. " if wave_count else ""
    return {
        "kind": "ltspice_asc_inspection",
        "message": ("LTspice drawing inspected. No simulation or DSP export. "
                    f"{wave_notice}Wiring and model binding were not verified. The previous circuit remains active."),
        "inspection": {
            "scope": "ltspice_asc_metadata_only",
            "source_sha256": drawing["source_sha256"],
            "encoding": drawing["encoding"],
            "symbol_instances": drawing["symbol_instances"],
            "explicit_x_instances": len(drawing["explicit_x_instances"]),
            "embedded_subcircuits": len(drawing["embedded_subcircuit_declarations"]),
            "file_reference_directives": len(drawing["external_file_reference_directives"]),
            **({"wave_output_directives": wave_count} if wave_count else {}),
            **{key: drawing[key] for key in ("symbol_definitions_loaded", "model_libraries_loaded",
                                             "connectivity_verified", "simulation_executed", "export_ready")},
        },
    }
