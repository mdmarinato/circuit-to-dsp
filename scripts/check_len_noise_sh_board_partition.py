"""Compare exact legacy schematic geometry with original placement-guide pad metadata."""
import argparse,csv,io,json,re,sys
from collections import Counter,defaultdict,deque
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from circuit2dsp.native_hierarchy_source import _parse_native,_literal
from circuit2dsp.native_pcb_pair import _children
from scripts.check_len_noise_sh_intake import pinned,inventory
from scripts.check_len_noise_sh_wire_graph import measure as wire_graph,parse

def atom(t):
    if not isinstance(t,str):raise ValueError("Invalid legacy board atom")
    if t.startswith('"'):return _literal(t)
    if not re.fullmatch(r'[^\s"()]+',t):raise ValueError("Invalid unquoted legacy board atom")
    return t

def code(t):
    if not isinstance(t,str) or not t.isascii() or not t.isdigit():raise ValueError("Invalid legacy net code")
    return int(t)

def field(fp,k):
    matches=[atom(x[2])for x in _children(fp,"fp_text")if x[1]==k]
    if len(matches)!=1 or not matches[0]:raise ValueError("Invalid legacy footprint field")
    return matches[0]

def board(raw):
    root=_parse_native(raw,"kicad_pcb")
    nets={}
    for row in _children(root,"net"):
        c,n=code(row[1]),atom(row[2])
        if len(row)!=3 or c in nets or n in nets.values() or (c==0)!=(n==""):
            raise ValueError("Invalid legacy board net declaration")
        nets[c]=n
    refs={};contacts={};anonymous=Counter()
    for fp in _children(root,"module"):
        ref=field(fp,"reference");value=field(fp,"value")
        if ref in refs:raise ValueError("Repeated legacy footprint reference")
        refs[ref]=value
        for pad in _children(fp,"pad"):
            pin=atom(pad[1]);nn=_children(pad,"net")
            if not pin:
                if nn or pad[2] not in ("thru_hole","np_thru_hole"):raise ValueError("Unexpected anonymous electrical pad")
                anonymous[pad[2]]+=1;continue
            if len(nn)!=1 or len(nn[0])!=3 or (ref,pin) in contacts:raise ValueError("Ambiguous numbered legacy pad")
            c,n=code(nn[0][1]),atom(nn[0][2])
            if not c or nets.get(c)!=n:raise ValueError("Board pad code/name disagreement")
            contacts[(ref,pin)]=c
    if len(nets)!=79 or len(refs)!=70 or len(contacts)!=234 or anonymous!={"thru_hole":4}:
        raise ValueError("Original placement-guide inventory differs")
    return refs,nets,contacts,dict(anonymous)

def compare(parts,contacts,nets):
    s={}
    for i,p in enumerate(parts):
        for r in p["pins"]:
            if r["reference"].startswith("#"):continue
            key=(r["reference"],r["pin"])
            if key in s and s[key]!=i:raise ValueError("Repeated package pin partitions disagree")
            s[key]=i
    if set(s)!=set(contacts):raise ValueError("Missing or extra numbered placement-guide contacts")
    fwd=defaultdict(set);rev=defaultdict(set)
    for key,part in s.items():
        c=contacts[key]
        if c not in nets or not c:raise ValueError("Invalid numbered pad net")
        fwd[part].add(c);rev[c].add(part)
    discrepant={i for i,cs in fwd.items() if len(cs)!=1 or any(len(rev[c])!=1 for c in cs)}
    mismatches=[]
    for i in sorted(discrepant):
        rows=[{"reference":r,"pin":p,"board_net":nets[contacts[(r,p)]]}for r,p in sorted(s)if s[(r,p)]==i]
        mismatches.append({"source_partition":i,"contacts":rows})
    return {"common_numbered_contacts":len(s),"source_partition_count":len(fwd),"board_partition_count":len(rev),
            "bijective_partition_count":len(fwd)-len(discrepant),"discrepant_partitions":mismatches,
            "bijective":not discrepant}

def endpoint_path(wires,start,end):
    direct=defaultdict(set)
    for a,b,c,d in wires:
        direct[(a,b)].add((c,d));direct[(c,d)].add((a,b))
    q=deque([(start,[start])]);seen={start}
    while q:
        pt,path=q.popleft()
        if pt==end:return [list(x)for x in path]
        for other in sorted(direct[pt]):
            if other not in seen:seen.add(other);q.append((other,path+[other]))
    raise ValueError("Independent literal endpoint route absent")

def bom(files,inv,refs):
    s={r["reference"]:r["value"]for r in inv["rows"]if not r["reference"].startswith("#")}
    b={}
    for row in csv.DictReader(io.StringIO(files["Noise-SH-BOM.csv"].decode())):
        if not row["Ref"]:continue
        names=row["Ref"].split()
        if len(names)!=int(row["Qty"]):raise ValueError("BOM quantity/reference disagreement")
        for ref in names:
            if ref in b:raise ValueError("Repeated BOM reference")
            b[ref]=row["Value"]
    return {"source_reference_count":len(s),"BOM_reference_count":len(b),
            "BOM_missing_source_refs":sorted(set(s)-set(b)),"BOM_extra_refs":sorted(set(b)-set(s)),
            "BOM_value_differences":[{"ref":k,"source":s[k],"BOM":b[k]}for k in sorted(set(s)&set(b))if s[k]!=b[k]],
            "placement_guide_missing_source_refs":sorted(set(s)-set(refs)),"placement_guide_extra_refs":sorted(set(refs)-set(s))}

def measure(directory):
    files=pinned(directory);inv=inventory(files);g=wire_graph(directory)["graph"];parts=g["pin_partitions"]
    refs,nets,contacts,anonymous=board(files["Noise-SH.kicad_pcb"])
    obs=compare(parts,contacts,nets)
    want=[{"J9":"10","jack":"J8"},{"J9":"15","jack":"J6"},{"J9":"20","jack":"J7"}]
    routes=[];w,_,_,_=parse(files["PanelMisc.sch"])
    for v in want:
        a=next(r for p in parts for r in p["pins"]if r["reference"]=="J9"and r["pin"]==v["J9"])
        b=next(r for p in parts for r in p["pins"]if r["reference"]==v["jack"]and r["pin"]=="T")
        routes.append({"header_pin":v["J9"],"source_jack_tip":v["jack"],"header_board_net":nets[contacts[("J9",v["J9"])]],
                       "jack_board_net":nets[contacts[(v["jack"],"T")]],"literal_endpoint_path":endpoint_path(w,tuple(b["at"]),tuple(a["at"]))})
    identity=bom(files,inv,refs)
    if obs["bijective"] or obs["bijective_partition_count"]!=75 or obs["source_partition_count"]!=78 or obs["board_partition_count"]!=78:
        raise ValueError("Original placement-guide mismatch observation changed")
    expected={frozenset((("J9",x["J9"]),(x["jack"],"T")))for x in want}
    if {frozenset((x["reference"],x["pin"])for x in v["contacts"])for v in obs["discrepant_partitions"]}!=expected:
        raise ValueError("Unexpected placement-guide discrepancy")
    if identity["BOM_missing_source_refs"]!=["J10","J11","J9"] or identity["BOM_extra_refs"] or identity["BOM_value_differences"] or identity["placement_guide_missing_source_refs"]!=["H1"] or identity["placement_guide_extra_refs"]:
        raise ValueError("Original BOM/placement-guide inventory differs")
    return {"scope":"legacy_literal_schematic_vs_original_placement_guide_pad_partitions",
            "board_net_codes":len(nets),"board_footprint_count":len(refs),"anonymous_pads":anonymous,
            "comparison":obs,"literal_endpoint_route_witnesses":routes,"BOM_identity":identity,
            "original_source_changed":False,"placement_guide_not_fabrication_source":True,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory),sort_keys=True,separators=(",",":"),allow_nan=False))
