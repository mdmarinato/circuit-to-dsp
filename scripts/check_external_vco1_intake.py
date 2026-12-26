"""Audit pinned third-party KiCad VCO topology without running a circuit simulation."""

import argparse
from contextlib import closing
from hashlib import sha256
from http.client import HTTPConnection
from http.server import HTTPServer
import json
from pathlib import Path
from threading import Thread
from unittest.mock import patch

from app import ConverterHandler
from circuit2vult.kicad import export_xml, parse_kicad_xml

REVISION = "20a4a35fc8c7e1b675316633a122c1617ed29869"
SOURCE_SHA256 = "81e7f97f3ddd502b86f08c7fdd8826d0d6ac252a3aa7a37d17d1a791bf5b4a42"
MIME = "application/vnd.kicad.netlist+xml"


def read_pinned(path):
    with path.open("rb") as stream:
        raw = stream.read(1024 * 1024)
    if sha256(raw).hexdigest() != SOURCE_SHA256:
        raise ValueError("Use the exact pinned source schematic; nothing was exported.")
    return raw


def post(address, route, data):
    with closing(HTTPConnection(*address, timeout=10)) as connection:
        connection.request("POST", route, data, {"Content-Type": MIME})
        response = connection.getresponse()
        return response.status, response.getheader("Content-Disposition"), response.read()


def inspect(path):
    xml = export_xml(read_pinned(path))
    root = parse_kicad_xml(xml)
    nets = {(contact.get("ref"), contact.get("pin")): net.get("name")
            for net in root.findall("nets/net") for contact in net.findall("node")}
    # Contacts from publisher's oscillator-core description, not a SPICE model.
    expected = {"C1.1": "/OOSC", "C1.2": "GND", "Q1.3": "/OOSC", "Q1.1": "GND",
                "Q1.2": "/CB", "Q2.1": "/CB", "D1.1": "/OOSC", "D1.2": "Net-(D1-A)",
                "U1.1": "/OOSC", "U1.2": "Net-(D1-A)", "U1.7": "GND", "U1.14": "+12V"}
    contacts = {key: nets.get(tuple(key.split("."))) for key in expected}
    if contacts != expected:
        raise ValueError("Core pin assignments do not match the expected native XML.")
    with HTTPServer(("127.0.0.1", 0), ConverterHandler) as server:
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        observations = []
        try:
            with patch("wave.open", side_effect=AssertionError("Unexpected audio")), \
                 patch("app.analyze_graph", side_effect=AssertionError("Unexpected model projection")):
                for mount in ("", "/circuit2vult"):
                    status, attachment, payload = post(server.server_address, mount + "/circuit-graph", xml)
                    review = json.loads(payload)
                    diagnostic = review.get("native_diagnostic", {})
                    if (status != 200 or attachment or set(review) !=
                        {"native_topology", "native_diagnostic", "message"}
                        or diagnostic.get("reference") != "C8" or diagnostic.get("code") != "unsupported_model"
                        or "previous circuit remains active" not in review.get("message", "")):
                        raise ValueError("Expected an inspection-only C8 refusal.")
                    status, attachment, payload = post(server.server_address, mount + "/convert", xml)
                    if status != 422 or attachment or b"before exporting DSP" not in payload:
                        raise ValueError("Unexpected direct-export response.")
                    observations.append({"mount": mount or "/", "review_http": 200, "export_http": status,
                                         "diagnostic": diagnostic, "topology": review["native_topology"]})
        finally:
            server.shutdown()
            worker.join()
    return {"scope": "connectivity and refusal only; no model, audio or Gate 8 credit",
            "revision": REVISION, "source_sha256": SOURCE_SHA256,
            "cad_tool": root.findtext("design/tool"),
            "board_revision": root.findtext("design/sheet/title_block/rev"),
            "core_contacts_checked": len(contacts),
            "contacts_sha256": sha256(json.dumps(contacts, sort_keys=True).encode()).hexdigest(),
            "observations": observations}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("schematic", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(inspect(args.schematic), indent=2))
    except (OSError, ValueError) as error:
        parser.exit(1, f"Intake refused: {error}\n")


if __name__ == "__main__":
    main()
