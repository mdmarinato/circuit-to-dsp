"""Run KiCad DRC on an exact original three-file snapshot, preserving refusals."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory


def summarize_drc(report, returncode):
    if returncode not in (0,5):
        raise ValueError("Unexpected CAD DRC exit code.")
    groups={}
    for key in ("violations","unconnected_items","schematic_parity"):
        rows=report.get(key)
        if not isinstance(rows,list):
            raise ValueError(f"Missing DRC report group: {key}")
        counts=Counter()
        for row in rows:
            if not isinstance(row,dict) or row.get("severity") not in ("error","warning","exclusion"):
                raise ValueError("Invalid DRC issue severity.")
            typ=row.get("type")
            if not isinstance(typ,str) or not re.fullmatch(r"[a-z0-9_]+",typ):
                raise ValueError("Invalid DRC issue type.")
            counts[(typ,row["severity"])]+=1
        groups[key]={"count":len(rows),"types":[{"type":typ,"severity":severity,"count":n}
                                                  for (typ,severity),n in sorted(counts.items())]}
    if not isinstance(report.get("ignored_checks"),list) or any(
            not isinstance(x,dict) or not isinstance(x.get("key"),str) for x in report["ignored_checks"]):
        raise ValueError("Missing or malformed DRC ignored-check inventory.")
    if set(report.get("included_severities",[]))!={"error","warning","exclusion"}:
        raise ValueError("Incomplete DRC severity selection.")
    total=sum(g["count"] for g in groups.values())
    if (returncode==0 and total) or (returncode==5 and not total):
        raise ValueError("DRC exit status and report issues disagree.")
    names=[]
    for item in report["unconnected_items"]:
        descriptions=[sub.get("description","") for sub in item.get("items",[])]
        labels=[re.search(r"\[([^\]]+)\]",str(description)) for description in descriptions]
        # Only report a label when both endpoints explicitly name the same net.
        if len(labels)==2 and all(labels) and labels[0].group(1)==labels[1].group(1):
            names.append(labels[0].group(1))
    return {"scope":"original_board_DRC_diagnostic_only","kicad_version":report.get("kicad_version"),
            "exit_code":returncode,"groups":groups,
            "ignored_checks":sorted(x["key"] for x in report["ignored_checks"]),
            "unconnected_reported_same_net_labels":sorted(names),
            "physical_fidelity":"not_run","copper_certified":False}


def run(directory, stem, expected):
    if not re.fullmatch(r"[A-Za-z0-9_-]+",stem):
        raise ValueError("Unsupported source basename.")
    names=[stem+suffix for suffix in (".kicad_sch",".kicad_pcb",".kicad_pro")]
    if set(names)!=set(expected):
        raise ValueError("Require exactly the original schematic, board and project configuration.")
    snapshots={}
    for name in names:
        data=(Path(directory)/name).read_bytes()
        if sha256(data).hexdigest()!=expected[name]:
            raise ValueError(f"Original project hash mismatch: {name}")
        snapshots[name]=data
    with TemporaryDirectory() as tmp:
        root=Path(tmp)
        for name,data in snapshots.items():
            (root/name).write_bytes(data)
        env=dict(os.environ)
        for key in ("XDG_CACHE_HOME","XDG_CONFIG_HOME","XDG_DATA_HOME"):
            p=root/key;p.mkdir();env[key]=str(p)
        process=subprocess.run(["kicad-cli","pcb","drc","--format","json","--severity-all",
                                "--schematic-parity","--exit-code-violations","-o","drc.json",stem+".kicad_pcb"],
                               cwd=root,env=env,capture_output=True,timeout=120)
        result=summarize_drc(json.loads((root/"drc.json").read_text()),process.returncode)
        if any((root/name).read_bytes()!=data for name,data in snapshots.items()):
            raise ValueError("CAD tool changed a source snapshot.")
    result["source_sha256"]=dict(expected)
    return result


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory",type=Path,required=True)
    parser.add_argument("--stem",required=True)
    parser.add_argument("--manifest",type=Path,required=True)
    args=parser.parse_args()
    print(json.dumps(run(args.directory,args.stem,json.loads(args.manifest.read_text())),indent=2))
