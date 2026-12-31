"""Attribute original FX DRC using exact board contact/outline evidence only."""
import argparse,json,os,re,subprocess,sys
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_fx_intake import pinned
from scripts.check_native_board_drc import summarize_drc
from circuit2dsp.native_pcb_pair import _children,_field
from scripts.check_len_vcf_sv_drc_attribution import regions,region
PARTITION_SHA="6bd07d7d23b39081f28049f0671565c51c6edb111d0f7cc3ec7fb0ae6f39c33c"
DRC_SHA="f19277999c9649c8da0751a35f697340f4fbd7c4dc6d2bf421b977dae0199b16"

def raw_drc(files):
    snapshots={k:v for k,v in files.items()if k.endswith((".kicad_sch",".kicad_pcb",".kicad_pro"))}
    with TemporaryDirectory()as tmp:
        root=Path(tmp);env=dict(os.environ)
        for k,v in snapshots.items():(root/k).write_bytes(v)
        for k in ("XDG_CACHE_HOME","XDG_CONFIG_HOME","XDG_DATA_HOME"):
            (root/k).mkdir();env[k]=str(root/k)
        proc=subprocess.run(["kicad-cli","pcb","drc","--format","json","--severity-all","--schematic-parity","--exit-code-violations",
                        "-o","drc.json","FX.kicad_pcb"],cwd=root,env=env,capture_output=True,timeout=120)
        report=json.loads((root/"drc.json").read_text())
        if any((root/k).read_bytes()!=v for k,v in snapshots.items()):raise ValueError("Original board source modified")
    return report,proc.returncode

def measure_once(directory):
    raw=(ROOT/"database/source-revision-audits/len-fx-board-partition-550.json").read_bytes()
    draw=(ROOT/"database/source-revision-audits/len-fx-drc-551.json").read_bytes()
    if sha256(raw).hexdigest()!=PARTITION_SHA or sha256(draw).hexdigest()!=DRC_SHA:raise ValueError("Prior exact FX evidence differs")
    p=json.loads(raw)["comparison"];prior=json.loads(draw)["result"];files=pinned(directory)
    root,boxes=regions(files["FX.kicad_pcb"]);fps={_field(f,"Reference"):f for f in _children(root,"footprint")}
    contacts=defaultdict(dict)
    for r in p["contacts"]:contacts[r["reference"]][r["pin"]]=r["board_net"]
    expected=Counter();pairs=[]
    for a,b in (("J4","J6"),("J5","J7")):
        regions_pair=tuple(sorted(region(dict(zip(("x","y"),map(float,_children(fps[ref],"at")[0][1:3]))),boxes)for ref in(a,b)))
        if len(set(regions_pair))!=2:raise ValueError("Original connector outline pair differs")
        labels=[n for pin,n in contacts[a].items()if contacts[b].get(pin)==n]
        expected.update((regions_pair,n)for n in labels)
        pairs.append({"references":[a,b],"regions":regions_pair,"same_number_label_count":len(labels)})
    if sum(expected.values())!=15:raise ValueError("Original candidate mating labels differ")
    report,exit_code=raw_drc(files);summary=summarize_drc(report,exit_code)
    if any(summary[k]!=prior[k]for k in ("groups","ignored_checks","exit_code","unconnected_reported_same_net_labels")):raise ValueError("Original DRC summary differs")
    observed=Counter();unconnected=[]
    for row in report["unconnected_items"]:
        items=row["items"];m=[re.search(r"\[([^\]]+)\]",v["description"])for v in items]
        if len(items)!=2 or not all(m)or m[0].group(1)!=m[1].group(1):raise ValueError("Unexpected DRC same-net anchor")
        label=m[0].group(1);rr=[]
        for item in items:
            try:rr.append(region(item["pos"],boxes))
            except ValueError:
                if label!="GND"or not item["description"].startswith("Zone [GND]"):raise
                rr.append(None)
        pair=tuple(sorted(rr))if None not in rr else None
        if pair is not None:observed[(pair,label)]+=1
        elif label!="GND"or rr!=[None,None]:raise ValueError("Unexpected unresolved endpoint")
        unconnected.append({"label":label,"regions":rr,"cross_outline_verified_by_anchor":pair is not None,
                            "descriptions":[v["description"]for v in items]})
    if observed!=Counter({k:v for k,v in expected.items()if k[1]!="GND"})or sum(x["label"]=="GND"for x in unconnected)!=1:
        raise ValueError("Non-GND anchor attribution differs")
    diffs={(v["reference"],v["pin"]):(v["board_net"],v["source_net"])for v in p["contacts"]if not v["exact_label"]}
    a1={str(v["module_pin"]):v["exact_literal_net"]for v in p["external_A1_socket_routes"]}
    matched=[];missing=[];fields=Counter();logos=[]
    for row in report["schematic_parity"]:
        if row["type"]=="net_conflict":
            net=re.fullmatch(r"Pad net \((.*?)\) doesn't match net given by schematic \((.*?)\)",row["description"])
            absent=re.fullmatch(r"No pad found for pin (\S+) \((.*?)\) in schematic",row["description"])
            if absent:
                if row["items"][0]["description"]!="Footprint A1"or a1.get(absent.group(1))!=absent.group(2):raise ValueError("Unexpected missing A1 warning")
                missing.append(absent.group(1))
            elif net:
                m=re.fullmatch(r".*?pad (\S+) \[(.*?)\] of (\S+)(?: on .*)?",row["items"][0]["description"],re.I)
                if not m or diffs.get((m.group(3),m.group(1)))!=net.groups()or m.group(2)!=net.group(1):raise ValueError("Parity label mismatch not exact source/board subject")
                matched.append((m.group(3),m.group(1)))
            else:raise ValueError("Unknown parity net conflict")
        elif row["type"]=="footprint_symbol_field_mismatch":
            m=re.match(r"Field '([^']+)' differs",row["description"])
            if not m:raise ValueError("Unknown field mismatch")
            fields[m.group(1)]+=1
        elif row["type"]=="extra_footprint":logos.append(row["items"][0]["description"])
    if len(matched)!=38 or set(matched)!=set(diffs)or len(missing)!=13 or set(missing)!=set(a1):
        raise ValueError("Exact original parity subject inventory differs")
    if set(logos)!={"Footprint G1","Footprint G2","Footprint G3","Footprint G4"}:raise ValueError("Original artwork warning inventory differs")
    return {"scope":"original_FX_DRC_attribution_no_waiver","partition_sha256":PARTITION_SHA,"DRC_sha256":DRC_SHA,
            "board_outlines_mm":boxes,"candidate_same_number_mating_pairs":pairs,"original_unconnected_reports":unconnected,
            "unconnected_cross_outline_anchor_count":sum(x["cross_outline_verified_by_anchor"]for x in unconnected),
            "parity_exact_renamed_contact_count":len(matched),"parity_exact_A1_missing_pad_count":len(missing),
            "field_warning_counts":dict(fields),"extra_artwork_warnings":sorted(logos),
            "original_DRC_exit":exit_code,"all_original_issues_retained":True,
            "copper_certified":False,"physical_mating_verified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

def measure(directory):
    a,b=measure_once(directory),measure_once(directory);key="original_unconnected_reports"
    def counts(rows):
        return Counter((x["label"],tuple(sorted(x["regions"]))if None not in x["regions"]else (None,None),x["cross_outline_verified_by_anchor"])for x in rows)
    if counts(a[key])!=counts(b[key])or any(a[k]!=b[k]for k in a if k!=key):raise ValueError("Repeated DRC attribution differs")
    a["repeated_DRC_label_region_multiset_equal"]=True
    a["repeated_DRC_representative_anchor_descriptions_equal"]=Counter(json.dumps(v,sort_keys=True)for v in a[key])==Counter(json.dumps(v,sort_keys=True)for v in b[key])
    a["second_run_reported_anchors"]=b[key]
    return a

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory),sort_keys=True,separators=(",",":"),allow_nan=False))
