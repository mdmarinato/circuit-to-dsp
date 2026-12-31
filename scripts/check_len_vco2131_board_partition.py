"""Exact SSI2131 VCO board code/name and numbered contact partition diagnostic.

The original anonymous mounting-hole references, repeated U8 breakout pads, DRC and native
strict refusal remain. No board-source repair or physical equivalence inferred.
"""
import argparse,json,sys
from collections import Counter,defaultdict
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_vco2131_intake import pinned,HASHES
from circuit2dsp.native_hierarchy_source import _parse_native,_literal
from circuit2dsp.native_pcb_pair import _children,_field
LEDGER_SHA="d8dc24095c64cfb0acd1637a79a8dd7526262821db5806e0e1cebe63d017ce22"
DRC_SHA="1724b580cb40d7ace0e032d328a81c6d7244a14ac117365d9d11d7ee9a1ce453"

def code(v):
    if type(v) is not str or not v.isascii() or not v.isdigit():raise ValueError("Invalid literal net code.")
    return int(v)

def inspect(root):
    names=set();nets={};footprints=defaultdict(list);contacts=defaultdict(list);anon=Counter()
    for n in _children(root,"net"):
        if len(n)!=3:raise ValueError("Invalid declaration.")
        c=code(n[1]);name=_literal(n[2])
        if c in nets or name in names or (c==0)!=(name==""):raise ValueError("Duplicate net code/name.")
        nets[c]=name;names.add(name)
    for fp in _children(root,"footprint"):
        ref=_field(fp,"Reference");footprints[ref].append(fp)
        for pad in _children(fp,"pad"):
            pin=_literal(pad[1]);assigned=_children(pad,"net")
            if len(assigned)>1:raise ValueError("Multiple pad nets.")
            n=None
            if assigned:
                c=code(assigned[0][1]);n=_literal(assigned[0][2])
                if nets.get(c)!=n or not n:raise ValueError("Board pad net code/name disagreement.")
            if not pin:
                if n is not None or pad[2] not in ("thru_hole","np_thru_hole"):raise ValueError("Unexpected anonymous pad.")
                anon[pad[2]]+=1
            else:
                if n is None:raise ValueError("Unassigned numbered pad.")
                contacts[(ref,pin)].append(n)
    duplicates={ref:fp for ref,fp in footprints.items() if len(fp)>1}
    if set(duplicates)!={"REF**"} or len(duplicates["REF**"])!=4:raise ValueError("Unexpected duplicate footprint reference.")
    for fp in duplicates["REF**"]:
        pads=_children(fp,"pad")
        if _field(fp,"Value")!="MountingHole_PCB_3.2mm_M3" or len(pads)!=1 or _literal(pads[0][1])!="" or pads[0][2]!="np_thru_hole":
            raise ValueError("Original repeated mounting-hole reference differs.")
    if anon!={"thru_hole":11,"np_thru_hole":4}:raise ValueError("Original anonymous pad population differs.")
    duplicated={k for k,v in contacts.items() if len(v)>1}
    if duplicated!={("U8",str(n)) for n in range(1,15)}:raise ValueError("Unexpected duplicated contact population.")
    for n in range(1,15):
        pads=[p for p in _children(footprints["U8"][0],"pad") if _literal(p[1])==str(n)]
        if sorted(p[2] for p in pads)!=["smd","thru_hole"]:raise ValueError("Original U8 breakout pad types differ.")
    return nets,contacts,anon,footprints

def compare(s,b):
    if set(s)!=set(b):raise ValueError("Missing or extra numbered board contact.")
    forward=defaultdict(set);reverse=defaultdict(set);rows=[];dups=[]
    for key in sorted(s):
        labels=b[key]
        if not labels or len(set(labels))!=1:raise ValueError("Conflicting duplicate pad assignments.")
        value=labels[0];forward[s[key]].add(value);reverse[value].add(s[key])
        if len(labels)>1:dups.append({"ref":key[0],"pin":key[1],"net":value,"pad_count":len(labels)})
        rows.append({"ref":key[0],"pin":key[1],"source_label":s[key],"board_label":value,"exact_label":s[key]==value})
    if any(len(v)!=1 for v in forward.values()) or any(len(v)!=1 for v in reverse.values()):raise ValueError("Numbered net partition split or merged.")
    return {"common_contacts":len(rows),"exact_label_matches":sum(v["exact_label"] for v in rows),
            "partition_count":len(forward),"renamed_label_pairs":{k:next(iter(v)) for k,v in sorted(forward.items()) if k not in v},
            "same_net_duplicate_pads":dups,"contacts":rows,"bijective_common_partition":True}

def negatives(s,b,root):
    results=[]
    def run(label,fn):
        try:fn()
        except ValueError as e:results.append({"control":label,"refused":True,"reason":str(e)})
        else:raise ValueError("Mutated board incorrectly accepted.")
    x=deepcopy(b);x[("U4","6")]=["GND"];run("wrong_control_net",lambda:compare(s,x))
    x=deepcopy(b);del x[("J14","4")];run("missing_stack_pin",lambda:compare(s,x))
    x=deepcopy(b);k=next(k for k,v in x.items() if len(v)>1);x[k][1]="wrong_net";run("duplicate_pad_conflict",lambda:compare(s,x))
    x=deepcopy(root);fp=next(f for f in _children(x,"footprint") if _field(f,"Reference")=="U4");n=_children(_children(fp,"pad")[0],"net")
    # Use a known pad with a net if the first pad is anonymous.
    if not n:n=next(_children(p,"net") for p in _children(fp,"pad") if _children(p,"net"))
    n[0][1]="0";run("pad_code_name_disagreement",lambda:inspect(x))
    x=deepcopy(root);hole=next(f for f in _children(x,"footprint") if _field(f,"Reference")=="REF**")
    _children(hole,"pad")[0][1]='"1"';run("numbered_mounting_hole",lambda:inspect(x))
    x=deepcopy(root);chip=next(f for f in _children(x,"footprint") if _field(f,"Reference")=="U8")
    next(p for p in _children(chip,"pad") if _literal(p[1])=="1" and p[2]=="smd")[2]="thru_hole"
    run("wrong_breakout_pad_type",lambda:inspect(x))
    return results

def measure(directory):
    raw=(ROOT/"database/source-revision-audits/len-vco2131-topology-510.json").read_bytes();dr=(ROOT/"database/source-revision-audits/len-vco2131-drc-509.json").read_bytes()
    if sha256(raw).hexdigest()!=LEDGER_SHA or sha256(dr).hexdigest()!=DRC_SHA:raise ValueError("Exact original receipt differs.")
    s={(v["ref"],p):n for v in json.loads(raw)["ledger"] for p,n in v["contacts"].items()}
    board=pinned(directory)["VCO-2131.kicad_pcb"];root=_parse_native(board,"kicad_pcb");nets,b,anon,fp=inspect(root);result=compare(s,b)
    return {"scope":"original_SSI2131_VCO_board_numbered_partition_code_and_breakout_diagnostic_only",
        "board_sha256":HASHES["VCO-2131.kicad_pcb"],"ledger_sha256":LEDGER_SHA,"drc_sha256":DRC_SHA,
        "net_codes_including_zero":len(nets),"board_unique_footprint_refs":len(fp),"board_footprints":sum(map(len,fp.values())),
        "repeated_mounting_hole_references":{k:len(v) for k,v in fp.items() if len(v)>1},"numbered_physical_pads":sum(map(len,b.values())),
        "anonymous_counts":dict(anon),"partition":result,"negative_controls":negatives(s,b,root),
        "original_DRC_exit":json.loads(dr)["result"]["exit_code"],"original_strict_refusal_retained":True,
        "copper_certified":False,"physical_fidelity":"not_run","whole_circuit_DSP_qualified":False}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory),sort_keys=True,separators=(",",":"),allow_nan=False))
