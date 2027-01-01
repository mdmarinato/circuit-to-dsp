"""Pinned original Common Input Logic Gates review, without copying artwork."""
import argparse
import json
import subprocess
from hashlib import sha256
from http.server import HTTPServer
from pathlib import Path
from threading import Thread

from scripts.check_super_scanner_intake import Quiet, call

HASHES = {"index.html": "c528be63d186972096e831f46e4d6922f33e0c61a7fbb4ae605ded5ed22e2e53",
          "Documentation.pdf": "4d915e38e5c633e916e64700f818e1c0de137e71312a87cf6cc5daa1837e6c9c"}
CHIPS = dict(AND="CD4081", OR="CD4071", XOR="CD4030", NAND="CD4011", NOR="CD4001", XNOR="CD4077")


def pinned(directory):
    data = {}
    for name, digest in HASHES.items():
        path = directory/name
        if path.is_symlink() or not path.is_file():
            raise ValueError("Missing source")
        data[name] = path.read_bytes()
        if sha256(data[name]).hexdigest() != digest:
            raise ValueError("Original differs")
    return data["Documentation.pdf"]


def measure(directory):
    pdf = pinned(directory)
    text = subprocess.check_output(["pdftotext", "-layout", "-", "-"], input=pdf).decode()
    flat = " ".join(text.split())
    for phrase in ("BMC 076. 4HP Common Input Logic Gates", "share a single input",
                   "threshold is set at .012V", "2.7K/2.2K", "does not show the ground fill plane",
                   *(f"{name} {part}" for name, part in CHIPS.items())):
        if phrase not in flat:
            raise ValueError(phrase)
    with HTTPServer(("127.0.0.1", 0), Quiet) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            routes = ("/circuit-graph", "/schematic-review?page=2", "/convert")
            results = {r: call(server.server_address, r, pdf, "application/pdf") for r in routes}
        finally:
            server.shutdown()
            thread.join()
    if [x["http"] for x in results.values()] != [422, 200, 422]:
        raise ValueError("Review boundary changed")
    return {"source_sha256": HASHES, "routes": results, "alternatives": CHIPS,
            "threshold_prose_v": .012, "ideal_drawn_v": 12/101,
            "output_prose_v": 5, "ideal_open_at_forced_12_v": 12*2.2/4.9,
            "whole_circuit_DSP_qualified": False, "measured": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    print(json.dumps(measure(parser.parse_args().directory), indent=2))
