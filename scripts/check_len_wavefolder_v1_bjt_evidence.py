"""Same exact v1 transistor orderings and source/guide pin geometry, no model substitution."""
import argparse,json,sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_wavefolder_v1_intake import pinned
from scripts.check_len_wavefolder_v1_topology import measure as topology
from scripts.check_len_wavefolder_bjt_evidence import checked,PDFS,PAGES
from circuit2dsp.native_hierarchy_source import _parse_native,_literal
from circuit2dsp.native_pcb_pair import _children,_field
PRIOR_SHA="e9b12feac8fc949f54d931d27a53cfd63773ee2eb6cbc3d4d5db9dad97616c52"
BOARD_SHA="62205bd3638d169fe8b184dba32ed9cf53d51da4255dccbb324b1f4aae7b1c38"

def measure(directory,prior_assets):
    files=pinned(directory);t=topology(directory);checked(prior_assets,PDFS);checked(prior_assets,PAGES)
    old=(ROOT/"database/source-revision-audits/len-wavefolder-bjt-evidence-350.json").read_bytes()
    br=(ROOT/"database/source-revision-audits/len-wavefolder-v1-board-580.json").read_bytes()
    if sha256(old).hexdigest()!=PRIOR_SHA or sha256(br).hexdigest()!=BOARD_SHA:raise ValueError("Exact prior manufacturer and original board receipts differ")
    old=json.loads(old);b=json.loads(br)["comparison"]["contacts"]
    exact={x["ref"]:x for x in t["ledger"]if x["ref"]in {f"Q{i}"for i in range(1,9)}}
    pairs={(x["reference"],x["pin"]):(x["source_net"],x["board_net"])for x in b}
    root=_parse_native(files["Wavefolder.kicad_pcb"],"kicad_pcb");rows=[]
    for fp in _children(root,"footprint"):
        ref=_field(fp,"Reference")
        if ref not in exact:continue
        mpn=old["original_manufacturer_fields"][ref]["part"]
        if exact[ref]["manufacturer_part"]!=mpn or _literal(fp[1])!="-lmp-misc:TO-92_Inline_Wide":
            raise ValueError("Original v1 exact manufacturer or footprint differs")
        pads=[]
        for p in _children(fp,"pad"):
            pin=_literal(p[1]);xy,=_children(p,"at");net,=_children(p,"net")
            a,b=pairs[ref,pin]
            if a!=exact[ref]["contacts"][pin]or b!=_literal(net[2]):raise ValueError("Exact v1 declared pad/source contact differs")
            pads.append({"pin":pin,"shape":p[3],"local_xy_mm":[float(xy[1]),float(xy[2])],"source_net":a,"board_net":b})
        pads.sort(key=lambda p:p["pin"])
        if [(p["pin"],p["shape"],p["local_xy_mm"])for p in pads]!=[("1","rect",[0.,0.]),("2","circle",[2.54,0.]),("3","circle",[5.08,0.])]:
            raise ValueError("Exact v1 original pin geometry differs")
        lines=[(s,e)for l in _children(fp,"fp_line")if _children(l,"layer")==[["layer",'"F.SilkS"']]for s in _children(l,"start")for e in _children(l,"end")]
        if not any(s[1:]==["0.74","1.85"]and e[1:]==["4.34","1.85"]for s,e in lines):
            raise ValueError("Original v1 flat-side geometry differs")
        rows.append({"ref":ref,"exact_MPN":mpn,"pads":pads})
    if len(rows)!=8:raise ValueError("Original eight transistor footprints differ")
    return {"scope":"original_v1_exact_transistor_manufacturer_and_pin_evidence_reuses_same_MPN_prior_study",
            "historical_V2_manufacturer_receipt_sha256":PRIOR_SHA,"original_v1_board_receipt_sha256":BOARD_SHA,
            "verified_manufacturer_pdf_sha256":PDFS,"verified_historical_manufacturer_page_sha256":PAGES,
            "prior_same_MPN_pin_review":old["datasheet_pin_review"],"prior_documented_model_search":old["model_search"],
            "historical_search_not_new_live_availability_claim":True,"source_NPN_datasheet_manufacturer_conflict":True,
            "original_v1_numbered_transistor_pads":sorted(rows,key=lambda x:x["ref"]),
            "installed_transistor_orientation_verified":False,"actual_transistor_model_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);p.add_argument("--prior-assets",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.prior_assets),sort_keys=True,separators=(",",":"),allow_nan=False))
