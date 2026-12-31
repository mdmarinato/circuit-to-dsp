"""Literal legacy wire graph, separately scoped from a qualified CAD export."""
import argparse,json,re,sys
from collections import Counter,defaultdict
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_noise_sh_intake import pinned,inventory
from scripts.check_len_noise_sh_literal_pins import measure as literal_pins

SHEETS=("PanelMisc.sch","Main.sch")
POWER_NAMES={"+12V","-12V","GND","+12VA","-12VA"}

class Partition:
    def __init__(self):self.parents={}
    def root(self,x):
        self.parents.setdefault(x,x)
        while self.parents[x]!=x:
            self.parents[x]=self.parents[self.parents[x]];x=self.parents[x]
        return x
    def join(self,a,b):
        x,y=self.root(a),self.root(b)
        if x!=y:self.parents[max(x,y)]=min(x,y)

def parse(raw):
    s=raw.decode()
    wires=[tuple(map(int,x))for x in re.findall(r'^Wire Wire Line\s*\n\s*(\d+) +(\d+) +(\d+) +(\d+)$',s,re.M)]
    if len(wires)!=len(re.findall(r'^Wire ',s,re.M)) or any((a==c)==(b==d)for a,b,c,d in wires):
        raise ValueError("Unsupported or zero-length exact legacy wire")
    if re.search(r'^Entry |^Text HLabel ',s,re.M):raise ValueError("Unsupported legacy bus or hierarchical port")
    marks=lambda k:[tuple(map(int,v))for v in re.findall(r'^'+k+r' ~ (\d+) +(\d+)$',s,re.M)]
    labels=[{"kind":k,"at":[int(x),int(y)],"name":n}for k,x,y,n in re.findall(r'^Text (GLabel|Label) (\d+) +(\d+) [^\n]*\n([^\n]+)',s,re.M)]
    if len(labels)!=len(re.findall(r'^Text (?:GLabel|Label) ',s,re.M)):raise ValueError("Malformed label")
    j,n=marks("Connection"),marks("NoConn")
    if len(j)!=len(re.findall(r"^Connection ",s,re.M)) or len(n)!=len(re.findall(r"^NoConn ",s,re.M)) or len(j)!=len(set(j)) or len(n)!=len(set(n)):
        raise ValueError("Malformed or duplicated legacy connectivity marker")
    return wires,j,n,labels

def on(pt,w):
    x,y=pt;a,b,c,d=w
    return min(a,c)<=x<=max(a,c) and min(b,d)<=y<=max(b,d)

def geometry(wires,junctions,anchors):
    ends={pt for a,b,c,d in wires for pt in ((a,b),(c,d))}
    points=ends|set(junctions)|set(anchors)
    p=Partition(); crossings=[]
    for i,(a,b,c,d) in enumerate(wires):
        p.root(("w",i))
        for e,f,g,h in wires[i+1:]:
            if a==c and f==h and on((a,f),(a,b,c,d)) and on((a,f),(e,f,g,h)):points.add((a,f))
            if b==d and e==g and on((e,b),(a,b,c,d)) and on((e,b),(e,f,g,h)):points.add((e,b))
    for pt in sorted(points):
        ix=[i for i,w in enumerate(wires)if on(pt,w)]
        if len(ix)>1 and pt not in ends and pt not in junctions:
            if pt in anchors:raise ValueError("Ambiguous anchor at unsplit wire crossing")
            crossings.append(list(pt));continue
        for i in ix:p.join(("p",*pt),("w",i))
        p.root(("p",*pt))
        if pt in junctions and (not ix or (len(ix)<2 and pt not in anchors)):
            raise ValueError("Explicit junction without wire and additional attachment")
    return p,crossings

def graph(files,rows):
    if re.search(rb'^Wire |^Text (?:GLabel|HLabel|Label) |^F[2-9] ',files["Noise-SH.sch"],re.M):
        raise ValueError("Unexpected root connectivity")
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
        if not r["reference"].startswith("#"):by_id[(r["reference"],r["pin"])].add(union.root(key))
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
            "unmarked_single_pins":isolated,"wire_only_partitions":len(wire_only)}

def measure(directory):
    files=pinned(directory);inventory(files);p=literal_pins(directory)
    result=graph(files,p["literal_pin_geometry"]["pins"])
    return {"scope":"literal_legacy_wire_endpoint_and_label_graph","graph":result,"source_changed":False,
            "original_CAD_export_qualified":False,"author_exact_power_library_verified":False,
            "external_construction_set_board_connectivity_verified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory),sort_keys=True,separators=(",",":"),allow_nan=False))
