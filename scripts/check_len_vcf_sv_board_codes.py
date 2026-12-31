"""Independent literal net code/name integrity on original VCF-SV board.

Known anonymous plated and mechanical pads are counted, never promoted to
electrical contacts. This diagnostic is not a replacement for pcb_inventory
and deliberately leaves the original strict anonymous-pad refusal in force.
"""
import argparse,json,sys
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_vcf_sv_intake import pinned,HASHES
from circuit2dsp.native_hierarchy_source import _parse_native,_literal
from circuit2dsp.native_pcb_pair import _children,_field

def numeric(v):
    if type(v) is not str or not v.isascii() or not v.isdigit():raise ValueError("Expected literal numeric net code.")
    return int(v)

def inspect(root):
    declarations={};names=set();refs=set();assignments=[];anonymous=Counter();unassigned_numbered=[]
    for row in _children(root,"net"):
        if len(row)!=3:raise ValueError("Malformed board net declaration.")
        code=numeric(row[1]);name=_literal(row[2])
        if code in declarations or name in names or (code==0)!=(name==""):raise ValueError("Duplicate or inconsistent net code/name.")
        declarations[code]=name;names.add(name)
    for fp in _children(root,"footprint"):
        ref=_field(fp,"Reference");key=ref.casefold()
        if key in refs:raise ValueError("Duplicate board footprint reference.")
        refs.add(key)
        for pad in _children(fp,"pad"):
            pin=_literal(pad[1]);nets=_children(pad,"net")
            if len(nets)>1:raise ValueError("Multiple pad net declarations.")
            if nets:
                n=nets[0]
                if len(n)!=3:raise ValueError("Malformed pad net declaration.")
                code=numeric(n[1]);name=_literal(n[2])
                if code not in declarations or declarations[code]!=name:raise ValueError("Board pad net code/name disagreement.")
            else:code=None;name=None
            if not pin:
                if code is not None or pad[2] not in ("thru_hole","np_thru_hole"):raise ValueError("Unexpected anonymous pad.")
                anonymous[pad[2]]+=1
            elif name is None or name=="":
                unassigned_numbered.append([ref,pin])
            else:assignments.append({"ref":ref,"pin":pin,"code":code,"label":name})
    if unassigned_numbered:raise ValueError("Unexpected unassigned numbered pad.")
    if anonymous!={"np_thru_hole":4,"thru_hole":10}:raise ValueError("Exact original anonymous pad population differs.")
    return {"declared_net_count_including_zero":len(declarations),"numbered_assignments":assignments,"anonymous_counts":dict(anonymous),
            "unassigned_numbered_pads":unassigned_numbered,"declared_nonzero_without_numbered_pad":sorted(set(declarations)-{0}-{v["code"] for v in assignments}),
            "footprint_count":len(refs)}

def negatives(root):
    rows=[]
    def probe(label,other):
        try:inspect(other)
        except ValueError as e:rows.append({"control":label,"refused":True,"reason":str(e)})
        else:raise ValueError("Altered board net metadata accepted.")
    other=deepcopy(root);f=next(v for v in _children(other,"footprint") if _field(v,"Reference")=="U1")
    pad=next(v for v in _children(f,"pad") if _literal(v[1])=="12")
    _children(pad,"net")[0][1]="2";probe("code_name_disagreement",other)
    other=deepcopy(root);other.append(deepcopy(_children(other,"net")[1]));probe("duplicate_code_name",other)
    other=deepcopy(root);other.append(deepcopy(_children(other,"footprint")[0]));probe("duplicate_footprint_ref",other)
    other=deepcopy(root);f=next(v for v in _children(other,"footprint") if _field(v,"Reference")=="RV1")
    pad=next(v for v in _children(f,"pad") if not _literal(v[1]));pad.append(["net","2",'"GND"']);probe("anonymous_plated_net_assignment",other)
    return rows

def measure(directory):
    board=pinned(directory)["VCF-SV.kicad_pcb"];root=_parse_native(board,"kicad_pcb")
    result=inspect(root)
    return {"scope":"original_VCF_SV_board_code_name_integrity_diagnostic_only","board_sha256":HASHES["VCF-SV.kicad_pcb"],
            **result,"negative_controls":negatives(root),"anonymous_electrical_pad_refusal_retained":True,
            "copper_certified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory),sort_keys=True,separators=(",",":"),allow_nan=False))
