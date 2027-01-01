"""Original BMC066 logical terminal inventory and linked candidate jack drawing."""
import argparse
import json
import sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc066_intake import pinned
from scripts.check_bmc103_jack_document import JACK_SHA,AUTHOR_LINK,DATASHEET
R=(("input1_shunt",100000,"IN1","gnd"),("input2_shunt",100000,"IN2","gnd"),
   *tuple((f"series_{ch}{out}",1000,f"Buffer{ch}",f"OUT{ch}{out}")for ch in (1,2)for out in "ABC"),
   ("positive_filter",10,"external_vp","vp"),("negative_filter",10,"external_vn","vn"))
C=(("positive_bulk",10e-6,"vp","gnd",True),("negative_bulk",10e-6,"gnd","vn",True),
   ("positive_bypass",1e-8,"vp","gnd",False),("negative_bypass",1e-8,"vn","gnd",False))
IC={"1":"Buffer1","2":"Buffer1","3":"IN1","4":"vn","5":"IN2","6":"Buffer2","7":"Buffer2","8":"vp"}
JACKS={"IN1":{"sleeve":"gnd","tip":"IN1","normal":None},
       "IN2":{"sleeve":"gnd","tip":"IN2","normal":"IN1"},
       **{f"OUT{ch}{out}":{"sleeve":"gnd","tip":f"OUT{ch}{out}","normal":None}for ch in(1,2)for out in"ABC"}}
HEADER={f"X1-{i}":("external_vn"if i<=2 else "external_vp"if i>=9 else "gnd")for i in range(1,11)}
def verify(res,caps,ic,jacks,header):
    for x,y in ((res,R),(caps,C),(ic,IC),(jacks,JACKS),(header,HEADER)):
        if x!=y:raise ValueError("Visible review roles changed")
    return 2*len(res)+2*len(caps)+len(ic)+sum(len(v)for v in jacks.values())+len(header)
def measure(directory,jack_pdf):
    import fitz
    d=pinned(directory)
    with fitz.open(stream=d["documentation.pdf"],filetype="pdf")as doc:
        if AUTHOR_LINK not in [q.get("uri")for q in doc[2].get_links()]:raise ValueError("Original author jack link differs")
    jp=Path(jack_pdf)
    if jp.is_symlink()or sha256(jp.read_bytes()).hexdigest()!=JACK_SHA:raise ValueError("Candidate drawing differs")
    with fitz.open(jp)as doc:
        if len(doc)!=1 or "Dimension in mm"not in doc[0].get_text():raise ValueError("Candidate drawing differs")
    incidence=verify(R,C,IC,JACKS,HEADER)
    return {"scope":"BMC066_original_visible_logical_role_inventory_and_author_linked_PJ323M_candidate",
            "source_sha256":sha256(d["documentation.pdf"]).hexdigest(),"resistors":R,"capacitors":C,"TL072_numbered_pin_roles":IC,
            "jack_symbol_logical_roles":JACKS,"logical_explicit_unconnected_jack_contacts":sum(v is None for j in JACKS.values()for v in j.values()),
            "Eurorack_drawing_contacts":HEADER,"logical_terminal_incidences":incidence,
            "author_jack_url":AUTHOR_LINK,"vendor_candidate_pdf_url":DATASHEET,"vendor_candidate_pdf_sha256":JACK_SHA,
            "vendor_candidate_numbered_roles":{"3":"sleeve","4":"tip","5":"normally_closed_tip_contact"},
            "author_symbol_numbered_jack_contacts_not_visible":True,"native_PCB_remap_or_ground_continuity_qualified":False,
            "actual_bypass_and_socket_population_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);p.add_argument("--jack",type=Path,required=True)
    a=p.parse_args();print(json.dumps(measure(a.directory,a.jack),sort_keys=True,separators=(",",":"),allow_nan=False))
