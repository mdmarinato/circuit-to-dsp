"""Review candidate devices against the visible DAC. Run with local TI PDFs only."""
from hashlib import sha256
from pathlib import Path
import subprocess

from scripts.check_bmc077_visible_roles import BUF

BUFFER = "0d1ae0a435e619f3f6272b4464b1288346ca4a5b6b81d8ecd6d4794651b81016"
PAIRS = ((3, 2), (5, 4), (7, 6), (9, 10), (11, 12), (14, 15))


def review(pdf, digest, phrases):
    if pdf.is_symlink() or not pdf.is_file() or sha256(pdf.read_bytes()).hexdigest() != digest:
        raise ValueError(f"Unverified candidate {pdf.name}")
    text = subprocess.check_output(["pdftotext", "-layout", pdf, "-"], text=True)
    flat = " ".join(text.split())
    for phrase in phrases:
        if phrase not in flat:
            raise ValueError(f"Missing data sheet condition {phrase}")


def buffer_pins(roles=BUF):
    expected = {1: "v5", 8: "gnd"}
    for bit, (source, output) in enumerate(PAIRS, 1):
        expected[source] = f"bit{bit}_in"
        expected[output] = f"bit{bit}_out"
    if roles != expected:
        raise ValueError("Buffer ports differ from the six ordered channels")
    return {"orderable": "CD4050BE", "revision": "SCHS046L", "sha256": BUFFER,
            "pins_1_to_16": [expected.get(i, "candidate_NC_source_absent") for i in range(1, 17)],
            "page_4_inverting_wording_conflicts_with_table_7_2": True,
            "table_7_2_output_for_low_high": [0, 1], "fitted_part_verified": False}


def review_buffer(directory):
    review(directory / "cd4050b.pdf", BUFFER, (
        "SCHS046L", "CD4050BE Active Production PDIP (N) | 16",
        "Pin Functions: CD4050B", "NC 13, 16", "G 2 O Inverting output 1. G = A",
        "CD4050B device is a noninverting hex buffer",
        "Table 7-2. Function Table for CD4050B INPUT OUTPUT A, B, C, D, E, F G, H, I, J, K, L H H L L"))
    return buffer_pins()
