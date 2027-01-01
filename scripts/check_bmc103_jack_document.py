"""Check the author's linked PJ-323M orderable and vendor drawing boundary."""
import argparse
import json
from hashlib import sha256
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.check_bmc103_intake import pinned

PRIOR = "ed864403241e9400fd38af293d2819fd4b2754c1034f1b874cc707e659aef92f"
JACK_SHA = "36cf86e977cce728195c58af98d6f2f7cd8f542cb3a3a49172592c467fd98fed"
AUTHOR_LINK = "https://www.taydaelectronics.com/hardware/3-5mm-plugs-jacks/pj-323m-3-5-mm-mono-phone-jack.html"
CURRENT_PRODUCT = "https://www.taydaelectronics.com/pj-323m-3-5-mm-mono-phone-jack.html"
DATASHEET = "https://www.taydaelectronics.com/datasheets/files/A-2557.pdf"


def measure(directory):
    import fitz
    raw = (ROOT / "database/source-revision-audits/bmc103-intake-699.json").read_bytes()
    if sha256(raw).hexdigest() != PRIOR:
        raise ValueError("Exact source review differs")
    originals = pinned(directory)
    with fitz.open(stream=originals["documentation.pdf"], filetype="pdf") as doc:
        links = [item.get("uri") for item in doc[2].get_links()]
        if AUTHOR_LINK not in links:
            raise ValueError("Author part link differs")
    jack = Path(directory) / "A-2557.pdf"
    if jack.is_symlink() or not jack.is_file() or sha256(jack.read_bytes()).hexdigest() != JACK_SHA:
        raise ValueError("Exact vendor drawing differs")
    with fitz.open(jack) as doc:
        if len(doc) != 1 or "Dimension in mm" not in doc[0].get_text():
            raise ValueError("Original vendor page differs")
    return {"scope": "BMC103_author_linked_candidate_jack_document_not_physical_pin_mapping",
            "intake_sha256": PRIOR, "author_bom_page": 3, "author_part_url": AUTHOR_LINK,
            "current_vendor_orderable_url": CURRENT_PRODUCT, "vendor_drawing_url": DATASHEET,
            "vendor_drawing_sha256": JACK_SHA, "vendor_sku": "A-2557",
            "vendor_mpn": "PJ-323M", "bom_quantity": 8,
            "vendor_drawing_numbered_roles": {"3": "sleeve", "4": "tip", "5": "normally_closed_tip_contact"},
            "vendor_drawing_closed_pair": [4, 5], "drawing_top_view_front_to_back": [3, 4, 5],
            "drawing_pitch_mm": [5.3, 5.8], "drawing_slot_mm": [2.5, .6],
            "drawing_dimension_tolerance_mm": .3, "author_symbol_numbered_contacts_visible": False,
            "native_pin_net_export_qualified": False, "native_footprint_remap_qualified": False,
            "actual_contact_and_assembly_qualified": False, "whole_circuit_DSP_qualified": False,
            "physical_fidelity": "not_run"}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--directory", type=Path, required=True)
    print(json.dumps(measure(p.parse_args().directory), sort_keys=True,
                     separators=(",", ":"), allow_nan=False))
