"""Exact v1 flat schematic numbered contacts vs original placement guide."""
import argparse,json,os,subprocess,sys
from collections import Counter,defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET
from copy import deepcopy
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_wavefolder_v1_intake import pinned
from scripts.check_len_mixer1_intake import review_xml
from circuit2dsp.native_hierarchy_source import _parse_native,_literal
from circuit2dsp.native_pcb_pair import _children,_field
from scripts.check_len_fx_board_partition import code

def export_xml(files):
    src=files["Wavefolder.kicad_sch"]
    with TemporaryDirectory()as tmp:
        d=Path(tmp);p=d/"Wavefolder.kicad_sch";p.write_bytes(src);env=dict(os.environ)
        for k in ("XDG_CACHE_HOME","XDG_CONFIG_HOME","XDG_DATA_HOME"):(d/k).mkdir();env[k]=str(d/k)
        subprocess.run(["kicad-cli","sch","export","netlist","--format","kicadxml","-o","fresh.xml",p.name],
                       cwd=d,env=env,check=True,capture_output=True,timeout=60)
        if p.read_bytes()!=src:raise ValueError("Source changed during native CAD export")
        return (d/"fresh.xml").read_bytes()

def board(raw):
    root=_parse_native(raw,"kicad_pcb");nets={};refs={};contacts={};anonymous=Counter()
    for n in _children(root,"net"):
        c,v=code(n[1]),_literal(n[2])
        if len(n)!=3 or c in nets or v in nets.values()or(c==0)!=(v==""):raise ValueError("Invalid original net declaration")
        nets[c]=v
    for fp in _children(root,"footprint"):
        ref,val=_field(fp,"Reference"),_field(fp,"Value")
        if ref in refs:raise ValueError("Repeated board footprint")
        refs[ref]=val
        for p in _children(fp,"pad"):
            pin=_literal(p[1]);nn=_children(p,"net")
            if not pin:
                if nn or p[2]!="thru_hole":raise ValueError("Unexpected anonymous electrical pad")
                anonymous[ref]+=1;continue
            if len(nn)!=1 or len(nn[0])!=3 or (ref,pin)in contacts:raise ValueError("Ambiguous numbered board contact")
            c,v=code(nn[0][1]),_literal(nn[0][2])
            if not c or nets.get(c)!=v:raise ValueError("Board pad code/name mismatch")
            contacts[ref,pin]=v
    if len(refs)!=61 or len(contacts)!=206 or anonymous!={"RV6":2,"RV8":2}:raise ValueError("Original placement guide population differs")
    return nets,refs,contacts,dict(anonymous)

def compare(s,b):
    if set(s)!=set(b):raise ValueError("Missing or extra numbered guide contacts")
    fwd=defaultdict(set);rev=defaultdict(set);rows=[]
    for k in sorted(s):
        fwd[s[k]].add(b[k]);rev[b[k]].add(s[k])
        rows.append({"reference":k[0],"pin":k[1],"source_net":s[k],"board_net":b[k],"exact_label":s[k]==b[k]})
    if any(len(v)!=1 for v in fwd.values())or any(len(v)!=1 for v in rev.values()):raise ValueError("Common partition split or merged")
    return {"common_contacts":len(rows),"partition_count":len(fwd),"literal_label_matches":sum(v["exact_label"]for v in rows),
            "bijective_common_partition":True,"contacts":rows}

def measure(directory):
    files=pinned(directory);xml=export_xml(files);review_xml(xml);r=ET.fromstring(xml)
    s={(p.get("ref"),p.get("pin")):n.get("name")for n in r.findall("nets/net")for p in n.findall("node")}
    nets,refs,b,anon=board(files["Wavefolder.kicad_pcb"]);o=compare(s,b)
    if o["partition_count"]!=77 or o["literal_label_matches"]!=90:raise ValueError("Original common partition differs")
    source={c.get("ref"):c.findtext("value")for c in r.findall("components/comp")}
    absent=sorted(set(source)-set(refs));extras=sorted(set(refs)-set(source))
    diffs=[{"reference":k,"source":source[k],"board":refs[k]}for k in sorted(set(source)&set(refs))if source[k]!=refs[k]]
    if absent!=["H1"]or extras:raise ValueError("Original source/guide component inventory differs")
    negatives=[]
    for name,mutation in (("wrong_Q1_pin",lambda x:x.update({("Q1","1"):"GND"})),("absent_header_pin",lambda x:x.pop(("J10","1")))):
        z=deepcopy(b);mutation(z)
        try:compare(s,z)
        except ValueError as e:negatives.append({"control":name,"refused":True,"reason":str(e)})
        else:raise ValueError("Board mutation escaped")
    return {"scope":"historical_wavefolder_v1_exact_common_numbered_pad_partitions","board_net_codes":len(nets),"board_refs":len(refs),
            "anonymous_plated_pads_by_ref":anon,"source_excluded_refs":absent,"board_extra_refs":extras,"literal_component_value_differences":diffs,
            "comparison":o,"negative_controls":negatives,"strict_default_gate_unchanged":True,
            "original_placement_guide_not_fabrication_source":True,"target_actual_external_mating_verified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory),sort_keys=True,separators=(",",":"),allow_nan=False))
