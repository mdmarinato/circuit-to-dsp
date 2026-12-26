"""Compare two unchanged owner-published Altium PDFs against local intake."""
import argparse
from contextlib import closing
from hashlib import sha256
from http.client import HTTPConnection
from http.server import HTTPServer
import json
from pathlib import Path
import threading
from unittest.mock import patch

import pdfplumber
from app import ConverterHandler


REVISION = "90b4eb0b66dc739f801ddb52e44a0a130fad2c95"
INPUTS = {
    "VCO_MainBoard_Schematic.PDF": (479742, "e43ee53d61ba82e1843c878d34be44bc84e9fff3184e02c471741006b5a4fa54"),
    "VCO_CtrlBoard_Schematic.PDF": (126284, "d71e3900f39809aa9e83fcda0bc5a482d1ed5bbdb42b5e74f269bd297dce959a"),
}


def checked_inputs(directory):
    for name, (length, digest) in INPUTS.items():
        path = directory / name
        with path.open("rb") as handle:
            data = handle.read(length + 1)
        if len(data) != length or sha256(data).hexdigest() != digest:
            raise ValueError(f"Source does not match the pinned revision: {name}")
        yield name, digest, data


def study(directory):
    from io import BytesIO

    inputs = list(checked_inputs(directory))
    results = []
    with HTTPServer(("127.0.0.1", 0), ConverterHandler) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        with patch("wave.open", side_effect=AssertionError("No WAV open")), \
                patch("wave.Wave_write.__init__", side_effect=AssertionError("No WAV generation")), \
                patch("wave.Wave_read.__init__", side_effect=AssertionError("No WAV input")):
            thread.start()
            try:
                for name, digest, data in inputs:
                    with pdfplumber.open(BytesIO(data)) as pdf:
                        classification = {"page_count": len(pdf.pages),
                                          "has_selectable_text": any(p.chars for p in pdf.pages),
                                          "image_count": sum(len(p.images) for p in pdf.pages)}
                    routes = []
                    for prefix in ("", "/circuit2vult"):
                        for route in ("/circuit-graph", "/analyze", "/convert"):
                            with closing(HTTPConnection("127.0.0.1", server.server_port, timeout=12)) as client:
                                client.request("POST", prefix + route, body=data,
                                               headers={"Content-Type": "application/pdf", "X-PDF-Intake": "1"})
                                response = client.getresponse()
                                payload = json.loads(response.read())
                            if (response.status != 422 or not payload.get("message")
                                    or {"source", "graph", "netlist", "artifacts", "kernel"} & payload.keys()):
                                raise ValueError(f"{name}: review changed intake at {prefix + route}")
                            routes.append({"route": prefix + route, "status": response.status,
                                           "message": payload["message"]})
                    results.append({"name": name, "sha256": digest, **classification, "routes": routes})
            finally:
                server.shutdown()
                thread.join(5)
    return {"revision": REVISION, "scope": "unaltered_external_schematic_pdf_intake_only",
            "results": results, "qualified_synth": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source_dir", type=Path)
    print(json.dumps(study(parser.parse_args().source_dir), indent=2))
