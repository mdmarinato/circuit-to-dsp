"""Attribute original v1 guide DRC to exact endpoints without copper waiver."""
import argparse,json,os,re,subprocess,sys
from collections import Counter
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_wavefolder_v1_intake import pinned
from scripts.check_native_board_drc import summarize_drc
from scripts.check_len_vcf_sv_drc_attribution import regions,region
P_SHA="62205bd3638d169fe8b184dba32ed9cf53d51da4255dccbb324b1f4aae7b1c38"
D_SHA="5ff14d0b51990298fefecc7d2418d347820c6ad7531581ca44055fb908b7d03b"

def raw_drc(files):
    snapshots={k:v for k,v in files.items()if k.endswith((".kicad_sch",".kicad_pcb",".kicad_pro"))}
    with TemporaryDirectory()as tmp:
        p=Path(tmp);env=dict(os.environ)
        for k,v in snapshots.items():(p/k).write_bytes(v)
        for k in ("XDG_CACHE_HOME","XDG_CONFIG_HOME","XDG_DATA_HOME"):(p/k).mkdir();env[k]=str(p/k)
        proc=subprocess.run(["kicad-cli","pcb","drc","--format","json","--severity-all","--schematic-parity","--exit-code-violations","-o","drc.json","Wavefolder.kicad_pcb"],cwd=p,env=env,capture_output=True,timeout=120)
        report=json.loads((p/"drc.json").read_text())
        if any((p/k).read_bytes()!=v for k,v in snapshots.items()):raise ValueError("Original source altered")
    return report,proc.returncode

def measure_once(directory):
    files=pinned(directory);praw=(ROOT/"database/source-revision-audits/len-wavefolder-v1-board-580.json").read_bytes()
    draw=(ROOT/"database/source-revision-audits/len-wavefolder-v1-drc-581.json").read_bytes()
    if sha256(praw).hexdigest()!=P_SHA or sha256(draw).hexdigest()!=D_SHA:raise ValueError("Prior exact evidence differs")
    board=json.loads(praw)["comparison"];prev=json.loads(draw)["result"]
    contacts={(x["reference"],x["pin"]):x["board_net"]for x in board["contacts"]}
    renamed={(x["reference"],x["pin"]):(x["board_net"],x["source_net"])for x in board["contacts"]if not x["exact_label"]}
    _,boxes=regions(files["Wavefolder.kicad_pcb"]);report,exit_code=raw_drc(files);s=summarize_drc(report,exit_code)
    if any(s[k]!=prev[k]for k in("groups","ignored_checks","exit_code","unconnected_reported_same_net_labels")):raise ValueError("Original DRC summary differs")
    unconnected=[];bound=[]
    for row in report["unconnected_items"]:
        items=row["items"];labels=[re.search(r"\[([^\]]+)\]",x["description"])for x in items]
        if len(items)!=2 or not all(labels)or labels[0].group(1)!=labels[1].group(1):raise ValueError("Original DRC label mismatch")
        label=labels[0].group(1);r=[region(x["pos"],boxes)for x in items];pins=[]
        for x in items:
            m=re.fullmatch(r".*?pad (\S+) \[(.*?)\] of (\S+)(?: on .*)?",x["description"],re.I)
            if m:
                k=(m.group(3),m.group(1))
                if contacts.get(k)!=label or m.group(2)!=label:raise ValueError("Exact endpoint pad/label mismatch")
                pins.append(list(k))
        if label!="GND":
            if len(pins)!=2 or r!=[0,0]or not any(x[0]=="J10"for x in pins):raise ValueError("Unexpected original front endpoint structure")
            bound.append(tuple(sorted(tuple(x)for x in pins)))
        unconnected.append({"label":label,"regions":r,"intra_front_region":r==[0,0],"subject_pads":pins,"descriptions":[x["description"]for x in items]})
    if len(bound)!=14 or len(set(bound))!=14 or sum(x["intra_front_region"]for x in unconnected)!=18:
        raise ValueError("Original within-front and cross-region population differs")
    matches=[];fields=Counter()
    for row in report["schematic_parity"]:
        if row["type"]=="net_conflict":
            m=re.fullmatch(r".*?pad (\S+) \[(.*?)\] of (\S+)(?: on .*)?",row["items"][0]["description"],re.I)
            n=re.fullmatch(r"Pad net \((.*?)\) doesn't match net given by schematic \((.*?)\)",row["description"])
            if not m or not n or renamed.get((m.group(3),m.group(1)))!=n.groups()or m.group(2)!=n.group(1):raise ValueError("Original parity warning not exact numbered pad label mismatch")
            matches.append((m.group(3),m.group(1)))
        elif row["type"]=="footprint_symbol_field_mismatch":
            m=re.match(r"Field '([^']+)' differs",row["description"])
            if not m:raise ValueError("Unexpected parity field")
            fields[m.group(1)]+=1
    if len(matches)!=116 or set(matches)!=set(renamed):raise ValueError("Original 116 label warnings not exact")
    return {"scope":"historical_wavefolder_v1_exact_DRC_endpoint_and_parity_attribution_without_waiver","prior_board_sha256":P_SHA,"prior_DRC_sha256":D_SHA,
            "board_outlines_mm":boxes,"unconnected_reports":unconnected,"front_region_unconnected_count":18,
            "front_region_exact_non_ground_header_pad_pairs":len(bound),"cross_region_GND_report_count":1,
            "parity_subject_label_match_count":len(matches),"field_warning_counts":dict(fields),"all_original_issues_retained":True,
            "actual_front_MCS_trace_connectivity_verified":False,"copper_certified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

def measure(directory):
    a,b=measure_once(directory),measure_once(directory);k="unconnected_reports"
    def count(r):return Counter((x["label"],tuple(sorted(x["regions"])),x["intra_front_region"])for x in r)
    if count(a[k])!=count(b[k])or any(a[x]!=b[x]for x in a if x!=k):raise ValueError("Repeated semantic DRC attribution differs")
    a["repeated_DRC_label_region_multiset_equal"]=True;a["second_run_reported_anchors"]=b[k]
    return a

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory),sort_keys=True,separators=(",",":"),allow_nan=False))
