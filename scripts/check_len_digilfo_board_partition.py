"""Original DigiLFO placement guide vs stamp-preserving source partitions."""
import argparse,itertools,json,sys
from collections import Counter,defaultdict
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from circuit2dsp.native_hierarchy_source import _parse_native
from circuit2dsp.native_pcb_pair import _children
from scripts.check_len_noise_sh_board_partition import atom,code,field
from scripts.check_len_digilfo_intake import pinned,inventory
from scripts.check_len_digilfo_wire_graph import measure as graph

def board(raw):
    root=_parse_native(raw,"kicad_pcb");nets={};refs={};contacts={};anon=Counter()
    for row in _children(root,"net"):
        c,n=code(row[1]),atom(row[2])
        if len(row)!=3 or c in nets or n in nets.values()or(c==0)!=(n==""):raise ValueError("Invalid board net code/name")
        nets[c]=n
    for fp in _children(root,"module"):
        ref,val=field(fp,"reference"),field(fp,"value")
        if ref in refs:raise ValueError("Duplicate original footprint")
        refs[ref]=val
        for p in _children(fp,"pad"):
            pin=atom(p[1]);nn=_children(p,"net")
            if not pin:
                if nn or p[2]not in("thru_hole","np_thru_hole"):raise ValueError("Unexpected anonymous electrical pad")
                anon[p[2]]+=1;continue
            if len(nn)!=1 or len(nn[0])!=3 or (ref,pin)in contacts:raise ValueError("Invalid numbered board contact")
            c,n=code(nn[0][1]),atom(nn[0][2])
            if not c or nets.get(c)!=n:raise ValueError("Board pad code/name mismatch")
            contacts[ref,pin]=c
    if len(nets)!=86 or len(refs)!=58 or len(contacts)!=232 or anon!={"thru_hole":4}:raise ValueError("Original placement guide population differs")
    return nets,refs,contacts,dict(anon)

def source(parts):
    result={}
    for i,p in enumerate(parts):
        for r in p["pins"]:
            ref=r["reference"]
            if ref.startswith("#"):continue
            identity=ref+"@"+r["stamp"]if ref.endswith("?")else ref
            k=(identity,r["pin"])
            if k in result and result[k]!=i:raise ValueError("Source repeated pin partition conflict")
            result[k]=i
    return result

def compare(s,b):
    f=defaultdict(set);rev=defaultdict(set)
    for k in set(s)&set(b):f[s[k]].add(b[k]);rev[b[k]].add(s[k])
    split=[i for i,g in sorted(f.items())if len(g)>1];merge=[i for i,g in sorted(rev.items())if len(g)>1]
    return {"common_contacts":len(set(s)&set(b)),"source_common_groups":len(f),"board_common_groups":len(rev),
            "split_source_groups":split,"merged_board_codes":merge,"bijective_common_partition":not split and not merge,
            "missing_contacts":[list(k)for k in sorted(set(s)-set(b))],"extra_contacts":[list(k)for k in sorted(set(b)-set(s))]}

def candidate_mapping(s,b,srcvalues,boardvalues):
    missing=set(s)-set(b);extra=set(b)-set(s)
    left=sorted({k[0]for k in missing});right=sorted({k[0]for k in extra})
    if left!=["C?@610DAFA9","C?@610DB012","J?@610DB006"]or right!=["C7","C8","J1"]:
        raise ValueError("Original unannotated reference boundary differs")
    result=[]
    for perm in itertools.permutations(right):
        m=dict(zip(left,perm))
        if any(srcvalues[a]!=boardvalues[v]for a,v in m.items()):continue
        candidate={(m.get(ref,ref),pin):i for (ref,pin),i in s.items()}
        if len(candidate)!=len(s):raise ValueError("Candidate identity collision")
        result.append({"conditional_stamp_to_board_reference":m,"partition_comparison":compare(candidate,b)})
    return result

def measure(directory):
    files=pinned(directory);inv=inventory(files);g=graph(directory)["graph"];s=source(g["pin_partitions"])
    nets,refs,b,anon=board(files["LFO-DigiVC.kicad_pcb"])
    common=compare(s,b)
    if common["common_contacts"]!=222 or common["source_common_groups"]!=84 or common["board_common_groups"]!=84 or not common["bijective_common_partition"]:
        raise ValueError("Exact common numbered source/guide partition differs")
    sourcevalues={r["reference"]+"@"+r["stamp"]if r["reference"].endswith("?")else r["reference"]:r["value"]for r in inv["rows"]if not r["reference"].startswith("#")}
    candidates=candidate_mapping(s,b,sourcevalues,refs)
    accepted=[x for x in candidates if x["partition_comparison"]["bijective_common_partition"]and not x["partition_comparison"]["missing_contacts"]and not x["partition_comparison"]["extra_contacts"]]
    if len(candidates)!=2 or len(accepted)!=1 or accepted[0]["partition_comparison"]["source_common_groups"]!=85:
        raise ValueError("Original conditional matching study differs")
    return {"scope":"literal_unannotated_stamp_identity_vs_original_placement_guide_numbered_pads",
            "board_net_codes":len(nets),"board_refs":len(refs),"anonymous_pads":anon,"unmodified_common_comparison":common,
            "value_compatible_candidate_permutations":candidates,"unique_candidate_partition_match":accepted[0]["conditional_stamp_to_board_reference"],
            "candidate_map_not_applied_to_source":True,"unannotated_source_renumbered":False,
            "original_placement_guide_not_fabrication_source":True,"actual_MCS_assembly_verified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory),sort_keys=True,separators=(",",":"),allow_nan=False))
