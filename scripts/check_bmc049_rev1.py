"""Verify original linked rev1 erratum and contrast rev1/rev2 without assuming fitted board."""
import argparse,json,subprocess,sys
from hashlib import sha256
from http.server import HTTPServer
from pathlib import Path
from threading import Thread
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_bmc049_intake import pinned,HASHES
from scripts.check_super_scanner_intake import Quiet,call

REV1_SHA="d04ab72ab116a4d3704ebbef96f3ce8e4e00cf753da9d65a418d0b192f392ac6"
REV1_LINK="http://bartonmusicalcircuits.com/atnmix/documentation1.pdf"
PRIOR="5a77e5093340d0d054d91da1ed95d8559a84d452487245c69e1c3053d94bcf3a"

def measure(directory):
    pinned(directory)
    if sha256((ROOT/"database/source-revision-audits/bmc049-intake-689.json").read_bytes()).hexdigest()!=PRIOR:
        raise ValueError("Exact rev2 receipt differs")
    links=subprocess.check_output(["pdfinfo","-url",str(directory/"documentation.pdf")],text=True,timeout=30)
    if REV1_LINK not in links:raise ValueError("Original explicit revision link differs")
    p=directory/"documentation1.pdf"
    if p.is_symlink() or not p.is_file():raise ValueError("Missing original linked rev1")
    raw=p.read_bytes()
    if sha256(raw).hexdigest()!=REV1_SHA:raise ValueError("Linked rev1 differs")
    text=" ".join(subprocess.check_output(["pdftotext","-layout",str(p),"-"],text=True,timeout=30).split())
    for phrase in ("Last updated 1-17-2023","PCB ERROR FOUND:","one more inverter in the output than it needs",
                   "Add a 1K resistor","four knob DC mixer","expand the mixer to eight channels"):
        if phrase not in text:raise ValueError("Original rev1 erratum differs")
    with HTTPServer(("127.0.0.1",0),Quiet) as s:
        t=Thread(target=s.serve_forever,daemon=True);t.start()
        try:
            result={route:call(s.server_address,route,raw,"application/pdf")
                    for route in ("/circuit-graph","/schematic-review?page=2","/convert")}
        finally:s.shutdown();t.join()
    if result["/convert"]["http"]==200:raise ValueError("Unqualified original unexpectedly converted")
    return {"scope":"BMC049_linked_author_rev1_erratum_vs_rev2_documented_revision",
            "rev1_pdf_sha256":REV1_SHA,"rev2_pdf_sha256":HASHES["documentation.pdf"],"prior_rev2_receipt_sha256":PRIOR,
            "original_pdf_annotation_url":REV1_LINK,"retrieved_https_url":"https://bartonmusicalcircuits.com/atnmix/documentation1.pdf",
            "rev1_date":"2023-01-17","rev2_date":"2023-04-17","rev1_pdf":result,
            "rev1_visible_cells":4,"rev2_visible_cells":5,
            "rev1_visible_post_cell_inversions_as_drawn":2,"rev2_visible_post_cell_inversions_as_drawn":1,
            "rev1_author_explicit_extra_output_inverter_error":True,
            "rev1_author_crossed_resistors_and_1k_output_revision":True,
            "actual_rev1_board_rework_or_population_qualified":False,
            "actual_rev2_knob_polarity_and_expansion_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory),sort_keys=True,separators=(",",":"),allow_nan=False))
