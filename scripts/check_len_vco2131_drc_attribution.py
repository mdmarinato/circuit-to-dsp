"""Attribute original SSI2131 VCO DRC to three outline/mating regions.

Preserve unresolved GND zone anchors, both starved thermal errors and any
parity warning items not bound to subject pads. No copper waiver.
"""
import argparse,json,os,re,subprocess,sys
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_vco2131_intake import pinned
from scripts.check_native_board_drc import summarize_drc
from circuit2dsp.native_hierarchy_source import _parse_native,_literal
from circuit2dsp.native_pcb_pair import _children,_field
from scripts.check_len_vcf_sv_drc_attribution import region
PARTITION_SHA="5ee8bbcbfd9b12608f35ed41912af6486c56ec1a93cc793addec159d32deeb0f"
DRC_SHA="1724b580cb40d7ace0e032d328a81c6d7244a14ac117365d9d11d7ee9a1ce453"

def regions(board):
    root=_parse_native(board,"kicad_pcb");edges=[]
    for g in _children(root,"gr_line"):
        if _children(g,"layer")!=[["layer",'"Edge.Cuts"']]:continue
        a=tuple(map(float,_children(g,"start")[0][1:3]));b=tuple(map(float,_children(g,"end")[0][1:3]))
        if a[0]!=b[0] and a[1]!=b[1]:raise ValueError("Unexpected nonrectangular outline edge.")
        edges.append((a,b))
    adj=defaultdict(set)
    for a,b in edges:adj[a].add(b);adj[b].add(a)
    if len(edges)!=12 or any(len(v)!=2 for v in adj.values()):raise ValueError("Exact closed edge population differs.")
    rest=set(adj);boxes=[]
    while rest:
        queue=[min(rest)];seen=set()
        while queue:
            a=queue.pop()
            if a in seen:continue
            seen.add(a);queue.extend(adj[a]-seen)
        rest-=seen;xs=sorted(set(v[0] for v in seen));ys=sorted(set(v[1] for v in seen))
        if len(xs)!=2 or len(ys)!=2 or seen!={(x,y) for x in xs for y in ys}:raise ValueError("Unexpected outline rectangle.")
        boxes.append([xs[0],ys[0],xs[1],ys[1]])
    boxes.sort()
    if len(boxes)!=3 or any(boxes[i][2]>=boxes[i+1][0] for i in range(2)):raise ValueError("Expected three disjoint outlines.")
    return root,boxes

def raw_drc(files):
    snapshots={k:v for k,v in files.items() if k.endswith((".kicad_sch",".kicad_pcb",".kicad_pro"))}
    with TemporaryDirectory() as tmp:
        root=Path(tmp);env=dict(os.environ)
        for k,v in snapshots.items():(root/k).write_bytes(v)
        for k in ("XDG_CACHE_HOME","XDG_CONFIG_HOME","XDG_DATA_HOME"):
            (root/k).mkdir();env[k]=str(root/k)
        proc=subprocess.run(["kicad-cli","pcb","drc","--format","json","--severity-all","--schematic-parity","--exit-code-violations",
            "-o","drc.json","VCO-2131.kicad_pcb"],cwd=root,env=env,capture_output=True,timeout=120)
        report=json.loads((root/"drc.json").read_text())
        if any((root/k).read_bytes()!=v for k,v in snapshots.items()):raise ValueError("Original board source modified.")
    return report,proc.returncode

def measure_once(directory):
    raw=(ROOT/"database/source-revision-audits/len-vco2131-board-partition-512.json").read_bytes()
    dr=(ROOT/"database/source-revision-audits/len-vco2131-drc-509.json").read_bytes()
    if sha256(raw).hexdigest()!=PARTITION_SHA or sha256(dr).hexdigest()!=DRC_SHA:raise ValueError("Exact original evidence differs.")
    p=json.loads(raw)["partition"];prior=json.loads(dr)["result"];files=pinned(directory)
    root,boxes=regions(files["VCO-2131.kicad_pcb"])
    refs={_field(f,"Reference"):f for f in _children(root,"footprint") if _field(f,"Reference").startswith("J")}
    contacts=defaultdict(dict)
    for v in p["contacts"]:contacts[v["ref"]][v["pin"]]=v["board_label"]
    expected=Counter();connectors=[]
    for a,b in (("J10","J16"),("J11","J17"),("J12","J14"),("J13","J15")):
        rr=[]
        for ref in (a,b):
            at=_children(refs[ref],"at")[0][1:3];rr.append(region(dict(zip(("x","y"),map(float,at))),boxes))
        pair=tuple(sorted(rr));labels=[n for pin,n in contacts[a].items() if contacts[b].get(pin)==n]
        for n in labels:expected[(pair,n)]+=1
        connectors.append({"references":[a,b],"regions":pair,"same_label_pins":len(labels)})
    if sum(expected.values())!=30:raise ValueError("Exact mating label population differs.")
    report,exit_code=raw_drc(files);summary=summarize_drc(report,exit_code)
    if any(summary[k]!=prior[k] for k in ("groups","ignored_checks","exit_code","unconnected_reported_same_net_labels")):raise ValueError("Original DRC summary differs.")
    observed=Counter();unconnected=[]
    for row in report["unconnected_items"]:
        items=row["items"];m=[re.search(r"\[([^\]]+)\]",v["description"]) for v in items]
        if len(items)!=2 or not all(m) or m[0].group(1)!=m[1].group(1):raise ValueError("Unexpected DRC endpoint labels.")
        label=m[0].group(1);rr=[]
        for item in items:
            try:rr.append(region(item["pos"],boxes))
            except ValueError:
                if label!="GND" or not item["description"].startswith("Zone [GND]"):raise
                rr.append(None)
        pair=tuple(sorted(rr)) if None not in rr else None
        if pair is not None:observed[(pair,label)]+=1
        elif label!="GND" or rr!=[None,None]:raise ValueError("Unexpected unresolved endpoint.")
        unconnected.append({"label":label,"regions":rr,"cross_outline_verified_by_anchor":pair is not None,
                            "descriptions":[v["description"] for v in items]})
    if observed!=Counter({k:v for k,v in expected.items() if k[1]!="GND"}):raise ValueError("Non-GND report does not match mating graph.")
    if sum(v[1]=="GND" for v in expected)!=2 or sum(v["label"]=="GND" for v in unconnected)!=2:
        raise ValueError("Original GND unresolved count differs.")
    diffs={(v["ref"],v["pin"]):(v["board_label"],v["source_label"]) for v in p["contacts"] if not v["exact_label"]}
    matched=[];unbound=[];fields=Counter();logos=Counter();duplicate=Counter()
    for row in report["schematic_parity"]:
        if row["type"]=="net_conflict":
            match=re.fullmatch(r".*?pad (\S+) \[(.*?)\] of (\S+)(?: on .*)?",row["items"][0]["description"],re.I)
            net=re.fullmatch(r"Pad net \((.*?)\) doesn't match net given by schematic \((.*?)\)",row["description"])
            if not net or p["renamed_label_pairs"].get(net.group(2))!=net.group(1):raise ValueError("Warning label pair not in exact partition.")
            if match and diffs.get((match.group(3),match.group(1)))==net.groups() and match.group(2)==net.group(1):
                matched.append((match.group(3),match.group(1)))
            else:unbound.append({"reported_item":row["items"][0]["description"],"board_label":net.group(1),"source_label":net.group(2)})
        elif row["type"]=="footprint_symbol_field_mismatch":
            m=re.match(r"Field '([^']+)' differs",row["description"])
            if not m:raise ValueError("Unexpected field warning.")
            fields[m.group(1)]+=1
        elif row["type"]=="extra_footprint":logos[row["items"][0]["description"]]+=1
        elif row["type"]=="duplicate_footprints":
            if len(row["items"])!=2 or row["items"][0]["description"]!=row["items"][1]["description"]:raise ValueError("Unexpected duplicate logo warning.")
            duplicate[row["items"][0]["description"]]+=1
    thermal=[{"description":v["description"],"items":[i["description"] for i in v["items"]]}
             for v in report["violations"] if v["type"]=="starved_thermal"]
    if len(matched)!=106 or set(matched)!=set(diffs) or unbound:
        raise ValueError("Exact VCO parity subject coverage differs.")
    if {t["items"][-1] for t in thermal}!={"PTH pad S [GND] of J4","PTH pad S [GND] of J8"}:
        raise ValueError("Original thermal subjects differ.")
    return {"scope":"original_SSI2131_VCO_DRC_attribution_no_waivers","original_DRC_sha256":DRC_SHA,"partition_sha256":PARTITION_SHA,
        "board_outlines_mm":boxes,"mating_pairs":connectors,"mating_label_unconnected":unconnected,
        "unconnected_cross_outline_anchor_count":sum(v["cross_outline_verified_by_anchor"] for v in unconnected),
        "parity_label_pair_matches":len(matched)+len(unbound),"parity_subject_pad_matches":len(matched),
        "unique_bound_subject_pads":len(set(matched)),"unbound_warning_subject_items":unbound,
        "unbound_literal_contact_ids":[list(k) for k in sorted(set(diffs)-set(matched))],
        "duplicated_warning_contacts":[list(k) for k,v in sorted(Counter(matched).items()) if v>1],
        "datasheet_field_warnings":dict(fields),"extra_footprint_warnings":dict(logos),"duplicate_footprint_warnings":dict(duplicate),
        "starved_thermal_errors":thermal,"original_DRC_exit":exit_code,"all_original_issues_retained":True,
        "copper_certified":False,"physical_mating_verified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

def measure(directory):
    first,second=measure_once(directory),measure_once(directory)
    key="mating_label_unconnected"
    def partition(rows):
        return Counter((r["label"],tuple(sorted(r["regions"])) if None not in r["regions"] else (None,None),
                        r["cross_outline_verified_by_anchor"]) for r in rows)
    if partition(first[key])!=partition(second[key]) or any(first[k]!=second[k] for k in first if k!=key):
        raise ValueError("Repeated DRC semantic attribution differs.")
    first["repeated_DRC_label_region_multiset_equal"]=True
    first["repeated_DRC_representative_anchor_descriptions_equal"]=Counter(json.dumps(v,sort_keys=True) for v in first[key])==Counter(json.dumps(v,sort_keys=True) for v in second[key])
    first["second_run_reported_anchors"]=second[key]
    return first

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory),sort_keys=True,separators=(",",":"),allow_nan=False))
