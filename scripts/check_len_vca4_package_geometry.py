"""Original SSI2164 breakout and LM4040 numbered/anonymous footprint geometry.

Pin roles are pinned to reviewed manufacturer documents. Geometry/declared
labels are not installed orientation, solder continuity or hardware integrity.
"""
import argparse,json,sys
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_vca4_intake import pinned
from scripts.check_len_vca4_parts import DOC_SHA,ROLES
from scripts.check_len_attenuverter_reference import PDF_SHA,vendor_assets
from circuit2dsp.native_hierarchy_source import _parse_native,_literal
from circuit2dsp.native_pcb_pair import _children,_field
PART_SHA="b6e92cedf5d986f22aaa549b24a8e2d772677e35520f25046ec74fe62c506fb7"

def package(root,part):
    fp={k:next(f for f in _children(root,"footprint") if _field(f,"Reference")==k) for k in ("U1","U2")}
    if _literal(fp["U1"][1])!="-lmp-misc:TO-92-2_Wide" or _literal(fp["U2"][1])!="-lmp-breakout:Breakout_DIP-SOIC-16_W15.24mm":
        raise ValueError("Exact original package footprint differs.")
    expected={(v["ref"],v["pin"]):v["board_label"] for v in part["contacts"]}
    def pads(k):
        out=[]
        for p in _children(fp[k],"pad"):
            pin=_literal(p[1]);n=_children(p,"net");xy=list(map(float,_children(p,"at")[0][1:3]))
            name=_literal(n[0][2]) if n else None
            if pin and expected.get((k,pin))!=name:raise ValueError("Original package pad label differs.")
            out.append({"label":pin,"type":p[2],"xy_mm":xy,"net":name})
        return out
    u1=sorted(pads("U1"),key=lambda v:v["xy_mm"]);u2=pads("U2")
    if [(p["label"],p["type"],p["xy_mm"],p["net"]) for p in u1]!=[("", "thru_hole",[0.,0.],None),("1","thru_hole",[2.54,0.],"+5VREF"),("2","thru_hole",[5.08,0.],"GND")]:
        raise ValueError("Exact original LM4040 geometry differs.")
    flat=[v for v in _children(fp["U1"],"fp_line") if _children(v,"layer")==[["layer",'"F.Fab"']] and _children(v,"start")[0][2]==_children(v,"end")[0][2]=="1.75"]
    if len(flat)!=1:raise ValueError("Original LM4040 flat-side drawing differs.")
    by=defaultdict(list)
    for p in u2:by[int(p["label"])].append(p)
    if len(u2)!=32 or set(by)!=set(range(1,17)):raise ValueError("Exact SSI2164 breakout population differs.")
    for pin,pads_ in by.items():
        smd=[v for v in pads_ if v["type"]=="smd"];pth=[v for v in pads_ if v["type"]=="thru_hole"]
        if len(smd)!=1 or len(pth)!=1 or smd[0]["net"]!=pth[0]["net"]:raise ValueError("Exact breakout pad pair differs.")
        j=pin-1 if pin<=8 else 16-pin
        expected_s=(5.145 if pin<=8 else 10.095,4.46+1.27*j)
        expected_t=(0 if pin<=8 else 15.24,2.54*j)
        if any(abs(a-b)>1e-9 for a,b in zip(smd[0]["xy_mm"],expected_s)) or any(abs(a-b)>1e-9 for a,b in zip(pth[0]["xy_mm"],expected_t)):
            raise ValueError("Original breakout pad geometry differs.")
    return u1,[{"pin":k,"manufacturer_role":ROLES[k],"pads":sorted(v,key=lambda p:p["type"])} for k,v in sorted(by.items())]

def measure(directory,pdf,archive):
    raw=(ROOT/"database/source-revision-audits/len-vca4-board-partition-491.json").read_bytes()
    if sha256(raw).hexdigest()!=PART_SHA:raise ValueError("Exact original partition receipt differs.")
    p=json.loads(raw)["partition"];file=pinned(directory)["VCA-4.kicad_pcb"]
    if sha256((Path(directory)/"ssi2164datasheet.pdf").read_bytes()).hexdigest()!=DOC_SHA:raise ValueError("Exact SSI2164 document differs.")
    vendor_assets(pdf,archive) # verifies exact TI document, model asset and package facts
    root=_parse_native(file,"kicad_pcb");u1,u2=package(root,p)
    return {"scope":"original_quad_VCA_LM4040_and_SSI2164_breakout_declared_geometry_only",
        "partition_sha256":PART_SHA,"SSI2164_document_sha256":DOC_SHA,"LM4040_document_sha256":PDF_SHA,
        "LM4040_TO92_manufacturer_pin_roles":{"1":"float_or_anode","2":"cathode","3":"anode"},
        "LM4040_source_abstract_labels":{"1":"cathode","2":"anode"},"LM4040_board_pads":u1,"LM4040_flat_side_y_mm":1.75,
        "SSI2164_breakout_pad_pairs":u2,"SSI2164_SMD_pitch_mm":1.27,"SSI2164_PTH_pitch_mm":2.54,
        "anonymous_plated_pad_refusal_retained":True,"installed_orientation_verified":False,"copper_certified":False,
        "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);p.add_argument("--pdf",type=Path,required=True);p.add_argument("--archive",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.pdf,a.archive),sort_keys=True,separators=(",",":"),allow_nan=False))
