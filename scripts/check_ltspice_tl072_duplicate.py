"""Check a pinned drawing's two TL072 declarations without running either model."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re

from circuit2dsp.ltspice_asc_inventory import _decode, inventory
from circuit2dsp.ltspice_asy_inventory import inventory_symbol

SOURCE = "700a5676bb7aa256ecc70551d0e95ede5ce165d8"
EXPECTED = {
    "drawing": "f8321c039790753958857ae36ac4951e9b553ffdd59649e384877a0e27ec6041",
    "symbol": "510405c474eab30ea81fa66f4578b7c8d3b1d9402d2e47f27718f0de7c9e6bce",
    "model": "1d698381c8f5970f9e0b032e34598a7acc0a30b8304efb647c74836cc315a6da",
}
START = re.compile(r"^\.subckt[ \t]+tl072\b.*$", re.I | re.M)
END = re.compile(r"^\.ends(?:[ \t]+tl072)?[ \t]*$", re.I | re.M)


def block(texts):
    matches = [(text, start) for text in texts for start in START.finditer(text)]
    if len(matches) != 1:
        raise ValueError("Expected exactly one TL072 declaration.")
    text, start = matches[0]
    stop = END.search(text, start.end())
    if (stop is None or re.search(r"^\.(?:subckt|ends)\b", text[start.end():stop.start()],
                                  re.I | re.M)):
        raise ValueError("Expected one terminated TL072 block.")
    return text[start.start():stop.end()]


def compare(drawing, symbol, model):
    checksums = {name: sha256(raw).hexdigest() for name, raw in
                 (("drawing", drawing), ("symbol", symbol), ("model", model))}
    if checksums != EXPECTED:
        raise ValueError("Use the three exact pinned originals.")
    lines, _ = _decode(drawing)
    payloads = [row.split(maxsplit=5)[5][1:].replace(r"\n", "\n")
                for row in lines if row.startswith("TEXT ") and row.split(maxsplit=5)[5].startswith("!")]
    embedded = block(payloads)
    external = block(["\n".join(_decode(model)[0])])
    if embedded != external:
        raise ValueError("The declarations are not text-identical after line-ending normalization.")
    ports = embedded.splitlines()[0].split()[2:]
    pins = [pin["label"] for pin in inventory_symbol(symbol)["pins_in_spice_order"]]
    instances = inventory(drawing)["symbol_counts"].get("TL072")
    if ports != list("12345") or pins != ["In+", "In-", "V+", "V-", "OUT"] or instances != 27:
        raise ValueError("Unexpected terminal order or occurrence count.")
    return {"source_commit": SOURCE, "source_sha256": checksums, "formal_ports": ports,
            "ordered_symbol_labels": pins, "symbol_instances": instances,
            "duplicate_block_sha256": sha256(embedded.encode()).hexdigest(),
            "identical_after_line_ending_normalization": True, "model_binding_verified": False,
            "connectivity_verified": False, "simulation_executed": False, "export_ready": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in EXPECTED:
        parser.add_argument(name, type=Path)
    paths = parser.parse_args()
    try:
        # Bounded reads even when an unrelated local file is passed by mistake.
        inputs = []
        for name in EXPECTED:
            with getattr(paths, name).open("rb") as stream:
                inputs.append(stream.read(256 * 1024 + 1))
        print(json.dumps(compare(*inputs), indent=2))
    except (OSError, ValueError) as exc:
        parser.exit(2, f"{exc}\n")


if __name__ == "__main__":
    main()
