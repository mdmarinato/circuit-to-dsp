"""Exact-document intake for the audited Barton BMC011 manual."""
import base64
from functools import lru_cache
from hashlib import sha256
import subprocess

from circuit2dsp.circuit_catalog import ROOT, load_record

RECORD = load_record("bmc011")
PDF_SHA256 = RECORD["documentation"]["sha256"]
MODEL = ROOT / RECORD["conversion"]["vult"]
NETLIST = ROOT / RECORD["conversion"]["netlist"]


@lru_cache(maxsize=1)
def audio_preview():
    compiler = ROOT / "node_modules/.bin/vultc"
    kernel = subprocess.check_output(
        [compiler, "-jscode", "-samplerate", "48000", MODEL], timeout=15
    )
    wav = subprocess.check_output(
        ["node", ROOT / "scripts/render_bmc011.cjs"], input=kernel, timeout=15
    )
    return base64.b64encode(wav).decode("ascii")


def conversion(include_audio=False):
    netlist = NETLIST.read_bytes()
    source = MODEL.read_bytes()
    validation = RECORD["validation"]
    result = {
        "kind": "verified_reference",
        "title": RECORD["name"],
        "designer": RECORD["designer"],
        "site": RECORD["site"],
        "readme": RECORD["readme"],
        "photo_url": RECORD["photo"]["url"],
        "documentation_url": RECORD["documentation"]["url"],
        "reference_audio": [{"input": item["input"], "url": item["url"]} for item in RECORD.get("reference_audio", [])],
        "status": RECORD["example"]["status"],
        "stimulus": {key: value for key, value in RECORD["conversion"]["audio_preview"].items() if key != "local_path"},
        "netlist_filename": NETLIST.name,
        "audio_filename": RECORD["conversion"]["audio_preview"]["local_path"].rsplit("/", 1)[-1],
        "pdf_sha256": PDF_SHA256,
        "filename": MODEL.name,
        "netlist": netlist.decode("utf-8"),
        "source": source.decode("utf-8"),
        "card": {
            "id": RECORD["id"],
            "documentation_revision": RECORD["documentation"]["revision"],
            "documentation_sha256": PDF_SHA256,
            "documentation_url": RECORD["documentation"]["url"],
            "netlist_sha256": sha256(netlist).hexdigest(),
            "vult_sha256": sha256(source).hexdigest(),
            "extraction": {
                "pin_audit": validation["pin_audit"],
                "automatic_topology": validation["automatic_topology"]["status"],
                "nominal_color_scan": validation["automatic_topology"]["nominal_color_scan"],
            },
            "model": validation["simulation"],
            "hardware": validation["paired_physical_audio"],
        },
    }
    if include_audio:
        result["wav"] = audio_preview()
    return result
