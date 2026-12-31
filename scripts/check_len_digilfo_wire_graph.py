"""DigiLFO literal legacy wire graph, preserving unannotated source identities."""
import argparse,json,re,sys
from collections import Counter,defaultdict
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_digilfo_intake import pinned,inventory
from scripts.check_len_digilfo_literal_pins import measure as literal_pins
from scripts.check_len_noise_sh_wire_graph import Partition,parse,geometry,on
SHEETS=("LFO-DigiVC.sch","Main.sch")
POWER_NAMES={"+12V","-12V","+5V","GND"}

def graph(files,rows):
    blocks=re.findall(rb'^\$Sheet\s*\n(.*?)^\$EndSheet',files["LFO-DigiVC.sch"],re.M|re.S)
    if len(blocks)!=1 or re.search(rb'^F[2-9] ',blocks[0],re.M):
        raise ValueError("Unexpected hierarchical sheet pins")
    union=Partition();pins=[];labels=[];nc=[];sheet_summary=[];wire_roots=[]
    for sheet in SHEETS:
        w,j,n,l=parse(files[sheet]);srows=[r for r in rows if r["sheet"]==sheet]
        anchors={tuple(r["at"])for r in srows+l}|set(n)
        geom,cross=geometry(w,j,anchors)
        def node(pt):return (sheet,*geom.root(("p",*pt)))
        for a in geom.parents:
            # Record even isolated wire segments in a later graph audit.
            union.root((sheet,*geom.root(a)))
        wire_roots.extend((sheet,*geom.root(("w",i)))for i in range(len(w)))
        for r in srows:
            pt=tuple(r["at"]);key=node(pt);union.root(key)
            pins.append((r,key))
            if r["reference"].startswith("#PWR"):
                if r["pin_name"] not in POWER_NAMES:raise ValueError("Unrecognized exact power symbol name")
                union.join(key,("global",r["pin_name"]))
                labels.append(({"sheet":sheet,"kind":"power","at":r["at"],"name":r["pin_name"]},key))
            elif r["reference"].startswith("#") and not r["reference"].startswith("#FLG"):
                raise ValueError("Unrecognized pseudo-reference")
        for r in l:
            key=node(tuple(r["at"]))
            alias=("global",r["name"]) if r["kind"]=="GLabel" else ("local",sheet,r["name"])
            union.join(key,alias);labels.append((dict(r,sheet=sheet),key))
        for pt in n:
            candidates=[r for r in srows if tuple(r["at"])==pt and not r["reference"].startswith("#")]
            if len(candidates)!=1 or any(on(pt,x)for x in w) or any(tuple(r["at"])==pt for r in l):
                raise ValueError("NoConn does not identify a sole unwired pin")
            nc.append((candidates[0],node(pt)))
        sheet_summary.append({"sheet":sheet,"wire_segments":len(w),"junctions":len(j),"no_connect_marks":len(n),
                              "global_labels":sum(r["kind"]=="GLabel"for r in l),"local_labels":sum(r["kind"]=="Label"for r in l),
                              "unsplit_crossings":cross})
    groups=defaultdict(lambda:{"pins":[],"labels":[]})
    for r,key in pins:groups[union.root(key)]["pins"].append(r)
    for r,key in labels:groups[union.root(key)]["labels"].append(r)
    by_id=defaultdict(set)
    for r,key in pins:
        if not r["reference"].startswith("#"):by_id[(r["reference"] if not r["reference"].endswith("?")else r["stamp"],r["pin"])].add(union.root(key))
    conflicts=[{"reference":r,"pin":p,"distinct_partitions":len(g)}for (r,p),g in sorted(by_id.items())if len(g)>1]
    no_connect_roots={union.root(k)for _,k in nc}
    for g in no_connect_roots:
        if len(groups[g]["pins"])!=1 or groups[g]["labels"]:raise ValueError("NoConn partition unexpectedly connected")
    wire_only={union.root(k)for k in wire_roots}-set(groups)
    nets=[];isolated=[]
    for key,g in sorted(groups.items()):
        if key in no_connect_roots:kind="explicit_no_connect"
        elif len(g["pins"])==1 and not g["labels"]:kind="unmarked_single_pin"
        else:kind="connected_or_named"
        item=dict(g,kind=kind)
        if kind=="unmarked_single_pin":isolated.append(g["pins"][0])
        nets.append(item)
    return {"sheets":sheet_summary,"pin_partitions":nets,"partition_counts":dict(Counter(x["kind"]for x in nets)),
            "named_global_signals":sorted({r["name"]for r,_ in labels if r["kind"]in("power","GLabel")}),
            "repeated_package_pin_partition_conflicts":conflicts,"explicit_no_connect_pins":[r for r,_ in nc],
            "unmarked_single_pins":isolated,"wire_only_partitions":len(wire_only),
            "unannotated_stamp_identities":sorted({(r["reference"],r["stamp"])for r,_ in pins if r["reference"].endswith("?")})}


def measure(directory):
    files=pinned(directory);inventory(files);p=literal_pins(directory)
    result=graph(files,p["literal_pin_geometry"]["pins"])
    return {"scope":"literal_digiLFO_legacy_wire_endpoint_and_label_graph_with_stamp_identity","graph":result,
            "source_changed":False,"unannotated_C_symbols_renamed":False,"original_CAD_export_qualified":False,
            "author_exact_DAC_library_verified":False,"external_construction_set_board_connectivity_verified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory),sort_keys=True,separators=(",",":"),allow_nan=False))
