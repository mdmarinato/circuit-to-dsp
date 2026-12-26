"""Read-only inventory of the exact five CA-72 oscillator bench libraries."""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re

PIN = {
    "mm-devices.lib": "56f0e7d0ca239a1cda2fdcf051dd2e0ee3844b26e61b053312e57b9193ce4212",
    "ua741.lib": "8f1f965183b6dd4dc5e86a012801b63c4dbf173426a25ece4165f5abc623ca0c",
    "board1-vco.lib": "8c36e3e42788fae4059f60a79d5e10fd48cf2b6625c7e5190571bb95383c3183",
    "board1-refs.lib": "f9020ec209c97acf5e1c01921f8ab5b4912b06cebd843a12c5deae6d222c0d5d",
    "board1-osc23.lib": "754c898380c14f9a3f3872020d822ab54a356bb3ab7835d8f2a8a945a5ee6fd3",
}
KINDS = {"q": {"npn", "pnp"}, "j": {"njf", "pjf"}, "d": {"d"}}
PINS = {"q": {3, 4}, "j": {3}, "d": {2}}


def records(text):
    previous = None
    for line, raw in enumerate(text.splitlines(), 1):
        row = raw.split(";", 1)[0].strip().lower()
        if not row or row.startswith("*"):
            continue
        if row.startswith("+"):
            if previous is None:
                raise ValueError("Orphan continuation.")
            previous = previous[0], previous[1] + " " + row[1:].strip()
        else:
            if previous is not None:
                yield previous
            previous = line, row
    if previous is not None:
        yield previous


def inventory(files):
    scopes = {None: {}}
    definitions = {}
    for name, source in files.items():
        scope = None
        for lineno, row in records(source):
            fields = row.split()
            tag = fields[0]
            if tag == ".subckt":
                if scope is not None or len(fields) < 3 or fields[1] in definitions:
                    raise ValueError(f"Invalid subcircuit declaration: {name}:{lineno}.")
                scope = fields[1]
                tail = fields[2:]
                stop = next((i for i, token in enumerate(tail)
                             if token == "params:" or "=" in token), len(tail))
                definitions[scope] = {"file": name, "line": lineno, "ports": tail[:stop],
                                      "rows": [], "local_models": {}}
                scopes[scope] = definitions[scope]["local_models"]
            elif tag == ".ends":
                if scope is None or fields != [".ends", scope]:
                    raise ValueError(f"Mismatched subcircuit end: {name}:{lineno}.")
                scope = None
            elif tag == ".model":
                match = re.match(r"\.model\s+(\w+)\s+(\w+)\s*\(", row)
                if not match or match[1] in scopes[scope]:
                    raise ValueError(f"Ambiguous model declaration: {name}:{lineno}.")
                scopes[scope][match[1]] = {
                    "kind": match[2], "parameters": sorted(set(re.findall(r"(\w+)\s*=", row))),
                }
            elif tag.startswith(".") or scope is None or tag[0] not in "rclqjdxvefgih":
                raise ValueError(f"Outside pinned inventory grammar: {name}:{lineno}.")
            else:
                definitions[scope]["rows"].append((lineno, row))
        if scope is not None:
            raise ValueError(f"Unclosed subcircuit in {name}.")
    result = {}
    for scope, item in definitions.items():
        available = scopes[None] | scopes[scope]
        counts, models, calls = Counter(), Counter(), Counter()
        four_terminal_bjt, controlled_poly, parameterized, thermal = [], [], [], []
        for lineno, row in item["rows"]:
            ref, *tail = row.split()
            kind = ref[0]
            counts[kind] += 1
            if kind == "x":
                prefix = next((i for i, tok in enumerate(tail)
                               if "=" in tok or tok == "params:"), len(tail))
                if prefix == 0:
                    raise ValueError(f"Missing subcircuit target: {scope}.{ref}.")
                target = tail[prefix - 1]
                if target not in definitions or prefix - 1 != len(definitions[target]["ports"]):
                    raise ValueError(f"Unresolved subcircuit or pin count: {scope}.{ref} -> {target}.")
                calls[target] += 1
            elif kind in KINDS:
                model = tail[-1]
                if len(tail) - 1 not in PINS[kind] or available.get(model, {}).get("kind") not in KINDS[kind]:
                    raise ValueError(f"Unresolved device model or pin count: {scope}.{ref} -> {model}.")
                models[model] += 1
                if kind == "q" and len(tail) == 5:
                    four_terminal_bjt.append({"ref": ref, "line": lineno, "bulk": tail[3]})
            if re.search(r"\bpoly\(", row):
                controlled_poly.append(ref)
            if "{" in row:
                parameterized.append(ref)
            if re.search(r"\btc[12]\s*=", row):
                thermal.append(ref)
        result[scope] = {k: item[k] for k in ("file", "line", "ports")}
        result[scope].update(kinds=dict(sorted(counts.items())), local_models=sorted(scopes[scope]),
                             model_instances=dict(sorted(models.items())), subcircuits=dict(sorted(calls.items())),
                             four_terminal_bjt=four_terminal_bjt, controlled_poly=controlled_poly,
                             parameterized_rows=parameterized, thermal_rows=thermal)
    return {"subcircuits": result, "global_models": scopes[None]}


def run(directory):
    files = {}
    for name, fingerprint in PIN.items():
        with (directory / name).open("rb") as stream:
            raw = stream.read(65537)
        if sha256(raw).hexdigest() != fingerprint:
            raise ValueError(f"Original library hash mismatch: {name}.")
        files[name] = raw.decode("utf-8")
    return {"scope": "static declarations and references; no simulator or top-level deck",
            "file_sha256": PIN, **inventory(files)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    print(json.dumps(run(parser.parse_args().directory), indent=2))
