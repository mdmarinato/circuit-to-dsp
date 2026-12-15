"""Prepare the locally stored Korg schematic and audit crop."""

import argparse
import hashlib
import json
from io import BytesIO
from pathlib import Path
import sys
from urllib.request import urlopen

import pdfplumber

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from circuit2dsp.converter import MONOTRON
from circuit2dsp.monotron_audit import FIXTURE

SOURCE_URL = "https://www.korg.com/download/global/monotron_delay_schematic/monotron_DELAY_sch.pdf"
MAX_BYTES = 10 * 1024 * 1024


def prepare(local_pdf):
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    destination = ROOT / fixture["source"]
    if local_pdf is None and destination.is_file():
        local_pdf = destination
    if local_pdf is None:
        with urlopen(SOURCE_URL, timeout=30) as response:
            data = response.read(MAX_BYTES + 1)
    else:
        with local_pdf.open("rb") as source:
            data = source.read(MAX_BYTES + 1)
    if hashlib.sha256(data).hexdigest() != MONOTRON:
        raise ValueError("The reference PDF SHA-256 differs from the audited revision.")

    with pdfplumber.open(BytesIO(data)) as document:
        page = document.pages[fixture["page"] - 1]
        crop = page.crop(tuple(fixture["crop"])).to_image(resolution=144, antialias=True)
        crop.save(FIXTURE.with_suffix(".png"), format="PNG")
    if local_pdf != destination:
        destination.write_bytes(data)
    print("Prepared the verified Monotron reference and audit crop.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", type=Path, help="Use a locally downloaded copy of the official reference.")
    try:
        prepare(parser.parse_args().pdf)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Reference preparation failed: {error}\n")
