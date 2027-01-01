"""Review original return normal roles and BOM-linked candidate part."""
import argparse
import json
import sys
from hashlib import sha256
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_bmc097_intake import pinned
from scripts.check_bmc103_jack_document import AUTHOR_LINK,JACK_SHA,DATASHEET

PRIOR="cf7f4bdd3bdb6253df40ae3e525525b2b0e92e7a582a522d91bb05ab87202aad"
JACK_PRIOR="2d52e39fa47669b62660e68c340144190cd0066bd12fe3945e8bec468631ffc4"


def measure(directory,jack_pdf):
    import fitz
    for name,digest in(("bmc097-intake-723.json",PRIOR),("bmc103-jack-document-702.json",JACK_PRIOR)):
        if sha256((ROOT/"database/source-revision-audits"/name).read_bytes()).hexdigest()!=digest:
            raise ValueError("Exact source review differs")
    originals=pinned(directory)
    with fitz.open(stream=originals["documentation.pdf"],filetype="pdf")as doc:
        links=[x.get("uri")for x in doc[3].get_links()]
    if AUTHOR_LINK not in links:raise ValueError("Author BOM link differs")
    p=Path(jack_pdf)
    if p.is_symlink()or not p.is_file()or sha256(p.read_bytes()).hexdigest()!=JACK_SHA:
        raise ValueError("Require exact vendor drawing")
    with fitz.open(p)as doc:
        if len(doc)!=1 or "Dimension in mm"not in doc[0].get_text():
            raise ValueError("Exact vendor page differs")
    return {"scope":"BMC097_author_linked_candidate_jack_and_visible_normal_roles",
            "intake_sha256":PRIOR,"prior_jack_receipt_sha256":JACK_PRIOR,
            "author_bom_page":4,"author_bom_quantity":8,"author_part_url":AUTHOR_LINK,
            "vendor_pdf_url":DATASHEET,"vendor_pdf_sha256":JACK_SHA,
            "vendor_numbered_roles":{"3":"sleeve","4":"tip","5":"normally_closed_tip_contact"},
            "vendor_closed_pair":[4,5],
            "visible_return_normal_roles":{"POSRET":"POSOUT","NEGRET":"NEGOUT"},
            "visible_output_series_ohm":1000,"author_symbol_contact_numbers_visible":False,
            "native_footprint_and_numbered_net_obtained":False,
            "actual_switching_and_polarity_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);p.add_argument("--jack-pdf",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.jack_pdf),sort_keys=True,separators=(",",":"),allow_nan=False))
