"""Original DRC endpoint attribution to two separated board outlines.

All DRC errors/warnings remain; label/region evidence cannot certify copper,
actual mating, correct assembly or the board-excluded thermal component.
"""
import argparse,json,os,re,subprocess,sys
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_vcf_sv_intake import pinned
from scripts.check_native_board_drc import summarize_drc
from circuit2dsp.native_hierarchy_source import _parse_native,_literal
from circuit2dsp.native_pcb_pair import _children,_field
PARTITION_SHA="e5b0c929cc2fa46302fb9e77907873d09b0d451a860c0051973b0277777a6b64"
DRC_SHA="b60ea22c864ea5a75af8465c8b2f1ff1f5a258ce1729a62bf14e1d84796860c7"

def regions(board):
    root=_parse_native(board,"kicad_pcb");edges=[]
    for g in _children(root,"gr_line"):
        layers=_children(g,"layer")
        if not layers or _literal(layers[0][1])!="Edge.Cuts":continue
        a=tuple(map(float,_children(g,"start")[0][1:3]));b=tuple(map(float,_children(g,"end")[0][1:3]))
        if a[0]!=b[0] and a[1]!=b[1]:raise ValueError("Unexpected nonrectangular board edge.")
        edges.append((a,b))
    if len(edges)!=8:raise ValueError("Exact board outline edge count differs.")
    adj=defaultdict(set)
    for a,b in edges:adj[a].add(b);adj[b].add(a)
    if any(len(v)!=2 for v in adj.values()):raise ValueError("Board edge components are not closed.")
    rest=set(adj);boxes=[]
    while rest:
        start=min(rest);queue=[start];seen=set()
        while queue:
            a=queue.pop()
            if a in seen:continue
            seen.add(a);queue.extend(adj[a]-seen)
        rest-=seen;xs=sorted(set(v[0] for v in seen));ys=sorted(set(v[1] for v in seen))
        if len(xs)!=2 or len(ys)!=2 or seen!={(x,y) for x in xs for y in ys}:raise ValueError("Unexpected board rectangle.")
        boxes.append([xs[0],ys[0],xs[1],ys[1]])
    boxes.sort()
    if len(boxes)!=2 or boxes[0][2]>=boxes[1][0]:raise ValueError("Expected two disjoint original outline regions.")
    return root,boxes

def region(pos,boxes):
    x,y=pos["x"],pos["y"]
    hits=[i for i,(x0,y0,x1,y1) in enumerate(boxes) if x0<=x<=x1 and y0<=y<=y1]
    if len(hits)!=1:raise ValueError("Endpoint outside or ambiguous among board regions.")
    return hits[0]

def raw_drc(files):
    snapshots={k:v for k,v in files.items() if k.endswith((".kicad_sch",".kicad_pcb",".kicad_pro"))}
    with TemporaryDirectory() as tmp:
        root=Path(tmp);env=dict(os.environ)
        for k,v in snapshots.items():(root/k).write_bytes(v)
        for k in ("XDG_CACHE_HOME","XDG_CONFIG_HOME","XDG_DATA_HOME"):
            (root/k).mkdir();env[k]=str(root/k)
        p=subprocess.run(["kicad-cli","pcb","drc","--format","json","--severity-all","--schematic-parity","--exit-code-violations",
            "-o","drc.json","VCF-SV.kicad_pcb"],cwd=root,env=env,capture_output=True,timeout=120)
        report=json.loads((root/"drc.json").read_text())
        if any((root/k).read_bytes()!=v for k,v in snapshots.items()):raise ValueError("Original source modified.")
    return report,p.returncode

def measure(directory):
    raw=(ROOT/"database/source-revision-audits/len-vcf-sv-board-partition-477.json").read_bytes()
    dr=(ROOT/"database/source-revision-audits/len-vcf-sv-drc-467.json").read_bytes()
    if sha256(raw).hexdigest()!=PARTITION_SHA or sha256(dr).hexdigest()!=DRC_SHA:raise ValueError("Original diagnostic receipts differ.")
    partition=json.loads(raw)["partition"];pinned_drc=json.loads(dr)["result"];files=pinned(directory)
    root,boxes=regions(files["VCF-SV.kicad_pcb"]);footprints={_field(f,"Reference"):f for f in _children(root,"footprint")}
    mating={}
    for ref in ("J10","J11"):
        f=footprints[ref];at=_children(f,"at")[0][1:3];mating[ref]=region(dict(zip(("x","y"),map(float,at))),boxes)
    if set(mating.values())!={0,1}:raise ValueError("Original mating pair not on distinct outlines.")
    labels={v["board_label"]:v["pin"] for v in partition["contacts"] if v["ref"]=="J10"}
    report,code=raw_drc(files);summary=summarize_drc(report,code)
    if any(summary[k]!=pinned_drc[k] for k in ("groups","ignored_checks","exit_code","unconnected_reported_same_net_labels")):
        raise ValueError("Exact original DRC summary differs.")
    unconnected=[]
    for row in report["unconnected_items"]:
        items=row["items"];m=[re.search(r"\[([^\]]+)\]",v["description"]) for v in items]
        if len(items)!=2 or not all(m) or m[0].group(1)!=m[1].group(1):raise ValueError("Original endpoint label differs.")
        label=m[0].group(1)
        if label not in labels:raise ValueError("Unconnected item is not a mating label.")
        regions_found=[]
        for v in items:
            try:regions_found.append(region(v["pos"],boxes))
            except ValueError:
                if label!="GND" or not v["description"].startswith("Zone [GND]"):raise
                regions_found.append(None)
        cross=set(regions_found)=={0,1}
        if not cross and (label!="GND" or regions_found!=[None,None]):raise ValueError("Unexpected non-cross-outline track endpoint.")
        unconnected.append({"board_label":label,"mating_pin":labels[label],"endpoint_regions":regions_found,
                            "both_reported_anchors_in_distinct_outlines":cross,
                            "descriptions":[v["description"] for v in items]})
    if {v["board_label"] for v in unconnected}!=set(labels) or len(unconnected)!=15:raise ValueError("Exact mating DRC label population differs.")
    mismatches={(v["ref"],v["pin"]):(v["board_label"],v["source_label"]) for v in partition["contacts"] if not v["exact_label"]}
    conflicts=[];logos=[];fields=Counter()
    for row in report["schematic_parity"]:
        if row["type"]=="net_conflict":
            match=re.fullmatch(r".*?pad (\S+) \[(.*?)\] of (\S+)",row["items"][0]["description"])
            net=re.fullmatch(r"Pad net \((.*?)\) doesn't match net given by schematic \((.*?)\)",row["description"])
            if not match or not net:raise ValueError("Unexpected exact original warning syntax.")
            pin,board,ref=match.groups()
            if mismatches.get((ref,pin))!=net.groups() or board!=net.group(1):raise ValueError("DRC conflict not bound to original label pair.")
            conflicts.append((ref,pin))
        elif row["type"]=="extra_footprint":
            ref=row["items"][0]["description"].removeprefix("Footprint ")
            if _children(footprints[ref],"pad"):raise ValueError("Extra board footprint has pads.")
            logos.append({"ref":ref,"value":_field(footprints[ref],"Value"),"pads":0})
        elif row["type"]=="footprint_symbol_field_mismatch":
            m=re.match(r"Field '([^']+)' differs",row["description"])
            if not m:raise ValueError("Unexpected field mismatch syntax.")
            fields[m.group(1)]+=1
    if len(conflicts)!=63 or set(conflicts)!=set(mismatches):raise ValueError("Original parity warning coverage differs.")
    types=[]
    for row in report["violations"]:
        if row["type"]=="footprint_type_mismatch":
            ref=row["items"][0]["description"].removeprefix("Footprint ")
            types.append({"ref":ref,"description":row["description"],"pad_types":[x[2] for x in _children(footprints[ref],"pad")]})
    return {"scope":"original_VCF_SV_DRC_attribution_only_no_waivers","partition_receipt_sha256":PARTITION_SHA,"original_DRC_receipt_sha256":DRC_SHA,
        "outline_boxes_mm":boxes,"mating_connector_regions":mating,"mating_label_unconnected_items":unconnected,
        "net_conflict_warnings":len(conflicts),"unique_label_mismatches":len(set(conflicts)),
        "duplicated_warning_contacts":[list(k) for k,v in sorted(Counter(conflicts).items()) if v>1],
        "extra_padless_logos":logos,"field_mismatch_counts":dict(fields),"original_footprint_type_errors":types,
        "original_DRC_exit":code,"original_strict_refusal_retained":True,"all_original_issues_retained":True,
        "copper_certified":False,"physical_mating_verified":False,"RT1_installed_verified":False,
        "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory),sort_keys=True,separators=(",",":"),allow_nan=False))
