"""Cross-check the BMC094 BOM-linked jack without assuming PCB numbering."""
import argparse
import json
import sys
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.check_bmc094_intake import pinned
from scripts.check_bmc103_jack_document import AUTHOR_LINK, JACK_SHA, DATASHEET

PRIOR = "274b04a208af613c4160011bdcf5f273aa9b77c26db8c410c36a8467846b6088"
JACK_PRIOR = "2d52e39fa47669b62660e68c340144190cd0066bd12fe3945e8bec468631ffc4"


def measure(directory, jack_pdf):
    import fitz
    for name, digest in (("bmc094-intake-709.json", PRIOR),
                         ("bmc103-jack-document-702.json", JACK_PRIOR)):
        if sha256((ROOT / "database/source-revision-audits" / name).read_bytes()).hexdigest() != digest:
            raise ValueError("Prior exact source receipt differs")
    prior = json.loads((ROOT / "database/source-revision-audits/bmc103-jack-document-702.json").read_bytes())
    source = pinned(directory)
    with fitz.open(stream=source["documentation.pdf"], filetype="pdf") as doc:
        links = [x.get("uri") for x in doc[2].get_links()]
    if AUTHOR_LINK not in links:
        raise ValueError("Original BOM link differs")
    path = Path(jack_pdf)
    if path.is_symlink() or not path.is_file() or sha256(path.read_bytes()).hexdigest() != JACK_SHA:
        raise ValueError("Exact vendor drawing differs")
    with fitz.open(path) as doc:
        if len(doc) != 1 or "Dimension in mm" not in doc[0].get_text():
            raise ValueError("Vendor drawing differs")
    if prior["vendor_drawing_numbered_roles"] != {"3":"sleeve","4":"tip","5":"normally_closed_tip_contact"}:
        raise ValueError("Candidate part evidence differs")
    return {"scope":"BMC094_BOM_linked_candidate_jack_roles_not_native_mapping",
            "intake_sha256":PRIOR,"prior_linked_jack_sha256":JACK_PRIOR,
            "author_bom_page":3,"author_bom_quantity":8,"author_bom_url":AUTHOR_LINK,
            "vendor_drawing_url":DATASHEET,"vendor_drawing_sha256":JACK_SHA,
            "vendor_numbered_roles":prior["vendor_drawing_numbered_roles"],
            "vendor_closed_pair":[4,5],
            "visible_channel_symbol_roles":{"tip":"68k_input_series","normal":"ground","sleeve":"ground"},
            "author_numbered_pin_mapping_obtained":False,
            "physical_contact_continuity_qualified":False,"whole_circuit_DSP_qualified":False,
            "physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--directory",type=Path,required=True);p.add_argument("--jack-pdf",type=Path,required=True)
    a=p.parse_args()
    print(json.dumps(measure(a.directory,a.jack_pdf),sort_keys=True,separators=(",",":"),allow_nan=False))
