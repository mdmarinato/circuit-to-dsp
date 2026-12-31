"""Exact FX board contact diagnostic, external ABE socket not a hardware claim."""
import argparse,json,sys
from collections import Counter,defaultdict
from pathlib import Path
from xml.etree import ElementTree as ET
from copy import deepcopy
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from circuit2dsp.native_hierarchy_source import _parse_native,_literal
from circuit2dsp.native_pcb_pair import _children,_field
from scripts.check_len_fx_intake import pinned,export_xml
from scripts.check_len_mixer1_intake import review_xml

def code(t):
    if not isinstance(t,str)or not t.isascii()or not t.isdigit():raise ValueError("Invalid board net code")
    return int(t)

def board(raw):
    root=_parse_native(raw,"kicad_pcb");nets={};names=set();refs={};contacts={};padless={};anonymous=Counter()
    for n in _children(root,"net"):
        c=code(n[1]);v=_literal(n[2])
        if len(n)!=3 or c in nets or v in names or (c==0)!=(v==""):raise ValueError("Invalid net declaration")
        nets[c]=v;names.add(v)
    for fp in _children(root,"footprint"):
        ref=_field(fp,"Reference");val=_field(fp,"Value")
        if ref in refs:raise ValueError("Repeated original footprint")
        refs[ref]=val;pads=_children(fp,"pad")
        if not pads:padless[ref]={"value":val,"footprint":_literal(fp[1])}
        for p in pads:
            pin=_literal(p[1]);n=_children(p,"net")
            if not pin:
                if n or p[2]not in("thru_hole","np_thru_hole"):raise ValueError("Anonymous electrical pad")
                anonymous[p[2]]+=1;continue
            if len(n)!=1 or len(n[0])!=3 or (ref,pin)in contacts:raise ValueError("Unassigned or duplicate numbered pad")
            c=code(n[0][1]);v=_literal(n[0][2])
            if not c or nets.get(c)!=v:raise ValueError("Board pad code/name disagreement")
            contacts[ref,pin]=v
    if len(refs)!=66 or len(contacts)!=193 or anonymous!={"np_thru_hole":2,"thru_hole":8}:
        raise ValueError("Original board population differs")
    if set(padless)!={"A1","G1","G2","G3","G4"}or padless["A1"]["value"]!="ABE-01"or not padless["A1"]["footprint"].endswith("Module_ABE_Horiz_NoPads"):
        raise ValueError("Original explicit padless external module boundary differs")
    return nets,refs,contacts,padless,dict(anonymous)

def compare(s,b):
    missing=set(s)-set(b)
    if missing!={("A1",str(i))for i in range(1,14)}or set(b)-set(s):
        raise ValueError("Missing or extra numbered board contacts outside A1")
    socket=[]
    for i in range(1,14):
        a,j=("A1",str(i)),("J9",str(i))
        if s[a]!=s[j]or b[j]!=s[a]:raise ValueError("Original A1/J9 numbered socket route mismatch")
        socket.append({"module_pin":i,"socket_pin":i,"exact_literal_net":s[a]})
    fwd=defaultdict(set);rev=defaultdict(set);rows=[]
    for k in sorted(set(s)&set(b)):
        fwd[s[k]].add(b[k]);rev[b[k]].add(s[k]);rows.append({"reference":k[0],"pin":k[1],"source_net":s[k],"board_net":b[k],"exact_label":s[k]==b[k]})
    if any(len(v)!=1 for v in fwd.values())or any(len(v)!=1 for v in rev.values()):raise ValueError("Common numbered contact partition split or merged")
    return {"common_contacts":len(rows),"partition_count":len(fwd),"literal_label_matches":sum(x["exact_label"]for x in rows),
            "bijective_common_partition":True,"source_contacts_without_board_pads":[list(k)for k in sorted(missing)],
            "external_A1_socket_routes":socket,"contacts":rows}

def measure(directory):
    files=pinned(directory);xml,_=export_xml(files);review_xml(xml);r=ET.fromstring(xml)
    s={(p.get("ref"),p.get("pin")):n.get("name")for n in r.findall("nets/net")for p in n.findall("node")}
    if len(s)!=206:raise ValueError("Original exact source contact population differs")
    nets,refs,b,padless,anon=board(files["FX.kicad_pcb"])
    o=compare(s,b)
    source={c.get("ref"):c.findtext("value")for c in r.findall("components/comp")}
    absent=sorted(set(source)-set(refs));extras=sorted(set(refs)-set(source));diff=[{"reference":k,"source":source[k],"board":refs[k]}for k in sorted(set(source)&set(refs))if source[k]!=refs[k]]
    if absent!=["A2","H1","H3","H5"]or extras!=["G1","G2","G3","G4"]:raise ValueError("Original excluded/graphic reference population differs")
    controls=[]
    for name,change in (("swap_socket_1_2",lambda x:x.update({("J9","1"):x[("J9","2")],("J9","2"):x[("J9","1")]})),
                        ("missing_socket",lambda x:x.pop(("J9","13"))),("invented_A1_pad",lambda x:x.update({("A1","1"):s[("A1","1")]}))):
        x=deepcopy(b);change(x)
        try:compare(s,x)
        except ValueError as e:controls.append({"control":name,"refused":True,"reason":str(e)})
        else:raise ValueError("Wrong external socket control escaped")
    return {"scope":"exact_original_FX_common_board_pad_metadata_and_A1_socket_routes","board_declared_net_codes":len(nets),
            "board_refs":len(refs),"padless_footprints":padless,"anonymous_pads":anon,"source_excluded_refs":absent,"board_artwork_refs":extras,
            "literal_common_component_value_differences":diff,"comparison":o,"negative_controls":controls,
            "source_modified":False,"strict_default_gate_unchanged":True,"actual_socket_mating_verified":False,
            "external_ABE01_DSP_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory),sort_keys=True,separators=(",",":"),allow_nan=False))
