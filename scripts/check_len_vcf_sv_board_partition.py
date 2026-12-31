"""Compare literal source/board numbered contact partitions separately.

This diagnostic does not waive strict native gate failures. Net name aliases
are accepted only as a bijection of common contact groups; duplicated same-net
pads, board-excluded wired RT1, anonymous pads and original DRC stay visible.
No routed copper continuity or physical assembly is inferred.
"""
import argparse,json,sys
from collections import defaultdict
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_vcf_sv_intake import pinned,HASHES
from circuit2dsp.native_hierarchy_source import _parse_native,_literal
from circuit2dsp.native_pcb_pair import _children,_field

LEDGER_SHA="3e38a9fc8ab036f71171a6098010fad6a248e0475050c53ace25b39052bd2b07"
DRC_SHA="b60ea22c864ea5a75af8465c8b2f1ff1f5a258ce1729a62bf14e1d84796860c7"

def source_map(ledger):
    return {(r["ref"],p):n for r in ledger for p,n in r["contacts"].items()}

def board_map(board):
    root=_parse_native(board,"kicad_pcb");contacts=defaultdict(list);anon=[]
    for fp in _children(root,"footprint"):
        ref=_field(fp,"Reference")
        for pad in _children(fp,"pad"):
            pin=_literal(pad[1]);net=_children(pad,"net")
            if len(net)>1:raise ValueError("Duplicate net declaration in original pad.")
            n=_literal(net[0][2]) if net else None
            if pin:contacts[(ref,pin)].append(n)
            else:anon.append({"ref":ref,"pad_type":pad[2],"net":n})
    return dict(contacts),anon

def compare(source,board):
    missing=set(source)-set(board);extra=set(board)-set(source)
    if missing!={("RT1","1"),("RT1","2")} or extra:raise ValueError("Unexpected missing/extra numbered contact.")
    if (source[("RT1","1")],source[("RT1","2")])!=(source[("H12","1")],source[("H13","1")]):
        raise ValueError("Exact wired thermal contact labels differ.")
    fwd=defaultdict(set);rev=defaultdict(set);same=0;rows=[];dups=[]
    for ref,pin in sorted(set(source)&set(board)):
        s=source[(ref,pin)];b=board[(ref,pin)]
        if not b or any(v is None for v in b) or len(set(b))!=1:
            raise ValueError("Missing or conflicting numbered board pad label.")
        if len(b)>1:
            if len(b)!=2 or ref not in ("RV6","RV7","RV8") or pin not in ("1","2","3"):
                raise ValueError("Unexpected duplicated board pad.")
            dups.append({"ref":ref,"pin":pin,"net":b[0],"physical_pad_count":len(b)})
        n=b[0];fwd[s].add(n);rev[n].add(s);same+=s==n
        rows.append({"ref":ref,"pin":pin,"source_label":s,"board_label":n,"exact_label":s==n})
    if any(len(v)!=1 for v in fwd.values()) or any(len(v)!=1 for v in rev.values()):
        raise ValueError("Source and board numbered contact partition diverges.")
    if len(dups)!=9:raise ValueError("Exact original duplicate pad population differs.")
    aliases={s:next(iter(v)) for s,v in sorted(fwd.items()) if s not in v}
    return {"common_numbered_contacts":len(rows),"literal_label_matches":same,
            "different_label_matches_by_partition":len(rows)-same,"common_net_partitions":len(fwd),
            "bijective_partition_on_common_contacts":True,"aliases":aliases,"source_excluded_missing_contacts":[list(v) for v in sorted(missing)],
            "same_net_duplicate_pads":dups,"source_board_hole_pair":{"H12.1":board[("H12","1")][0],"H13.1":board[("H13","1")][0]},
            "contacts":rows}

def negatives(s,b):
    result=[]
    def probe(name,changed):
        try:compare(s,changed)
        except ValueError as e:result.append({"control":name,"refused":True,"reason":str(e)})
        else:raise ValueError("Altered board contact accepted.")
    x=deepcopy(b);x[("U1","12")]=["GND"];probe("frequency_pin_wrong_ground",x)
    x=deepcopy(b);x[("R23","2")]=["changed_only_one_contact"];probe("split_named_partition",x)
    x=deepcopy(b);x[("RV6","1")][1]="GND";probe("duplicate_pad_conflict",x)
    x=deepcopy(b);del x[("J10","9")];probe("missing_mating_contact",x)
    x=deepcopy(b);x[("H12","1")]=["GND"];probe("thermal_wire_hole_wrong_ground",x)
    return result

def measure(directory):
    raw=(ROOT/"database/source-revision-audits/len-vcf-sv-topology-469.json").read_bytes()
    dr=(ROOT/"database/source-revision-audits/len-vcf-sv-drc-467.json").read_bytes()
    if sha256(raw).hexdigest()!=LEDGER_SHA or sha256(dr).hexdigest()!=DRC_SHA:raise ValueError("Exact original evidence differs.")
    ledger=json.loads(raw);drc=json.loads(dr)["result"]
    files=pinned(directory);board,anon=board_map(files["VCF-SV.kicad_pcb"]);s=source_map(ledger["ledger"])
    result=compare(s,board)
    return {"scope":"original_VCF_SV_numbered_common_contact_partition_diagnostic_only",
        "ledger_sha256":LEDGER_SHA,"board_sha256":HASHES["VCF-SV.kicad_pcb"],"drc_sha256":DRC_SHA,
        "source_total_numbered_contacts":len(s),"board_unique_numbered_contacts":len(board),
        "board_total_numbered_physical_pad_labels":sum(len(v) for v in board.values()),"anonymous_pads":anon,
        "partition":result,"negative_controls":negatives(s,board),"original_DRC_exit":drc["exit_code"],
        "original_unconnected_items":drc["groups"]["unconnected_items"]["count"],
        "original_strict_refusal_retained":True,"copper_continuity_verified":False,"RT1_installed_verified":False,
        "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory),sort_keys=True,separators=(",",":"),allow_nan=False))
