"""Query actual owned diagnostic DPF precision negotiation without unsupported processing."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from scripts import build_native_shared_bits_plugin as builder
from scripts import check_native_holdout_spectral_attribution as attribution
from scripts.build_plugin import require_clean_guarded_dpf

ABI_SHA="d69da2c11cd0e1cc3c0dd1c5459a2bd58fddc87080100a48286555375b447591"
SOURCE=Path(__file__).resolve().parents[1]/"plugins/query_diagnostic_precision.cpp"


def parse(text,abi,count):
    lines=[s.split() for s in text.splitlines()]
    if abi=="clap":
        if len(lines)!=2 or any(len(x)!=4 for x in lines) or [x[0] for x in lines]!=["input","output"]:
            raise ValueError("Malformed CLAP port query.")
        ports={}
        for k,c,flags,supported in lines:
            flags=int(flags)
            if int(c)!=(1 if k=="input" else count) or supported not in ("0","1") or bool(flags&2)!=bool(int(supported)):
                raise ValueError("CLAP port precision witness differs.")
            ports[k]={"channels":int(c),"flags":flags,"supports64":bool(int(supported))}
        return {"ports":ports,"supports64":all(p["supports64"] for p in ports.values()),"processing_attempted":False}
    if abi=="vst3":
        if len(lines)!=4 or [x[0] for x in lines]!=["input","output","sample32","sample64"] or [len(x) for x in lines]!=[2,2,3,3]:
            raise ValueError("Malformed VST3 precision query.")
        if int(lines[0][1])!=1 or int(lines[1][1])!=count:raise ValueError("VST3 ports differ.")
        results={}
        for k,code,yes in lines[2:]:
            if yes not in ("0","1") or (int(code)==0)!=bool(int(yes)):raise ValueError("VST3 result differs.")
            results[k]={"raw_code":int(code),"supported":bool(int(yes))}
        return {"ports":{"input":1,"output":count},**results,"supports64":results["sample64"]["supported"],"processing_attempted":False}
    raise ValueError("Unknown diagnostic ABI.")


def run(dpf,root,report_path):
    dpf=Path(dpf).resolve();root=Path(root).resolve()
    if subprocess.check_output(["git","-C",str(dpf),"rev-parse","HEAD"],text=True).strip()!=builder.DPF_REV:
        raise ValueError("Pinned DPF changed.")
    require_clean_guarded_dpf(dpf)
    prior=attribution.exact_report(report_path,ABI_SHA)
    if prior["status"]!="measured" or not prior["abi_qualified"] or [tuple(v["selection"]) for v in prior["variants"]]!=list(builder.SELECTIONS):
        raise ValueError("Owned module qualification receipt differs.")
    with TemporaryDirectory() as tmp:
        hosts={}
        for abi,macro,inc in (("clap","C2_QUERY_CLAP",dpf),("vst3","C2_QUERY_VST3",dpf/"distrho/src")):
            exe=Path(tmp)/abi
            subprocess.run(["g++","-O2","-std=c++17","-Wall","-Wextra","-Werror","-D"+macro,"-I",str(inc),str(SOURCE),"-ldl","-o",str(exe)],check=True,timeout=90)
            hosts[abi]=exe
        rows=[]
        for i,(selection,pr) in enumerate(zip(builder.SELECTIONS,prior["variants"],strict=True)):
            folder=root/f"i{i}";receipt=json.loads((folder/"receipt.json").read_text())
            if receipt!=pr["receipt"]:raise ValueError("Owned build receipt changed.")
            binaries=builder.validate(selection,folder,receipt);case,*_=builder.owned_sources(selection)
            query={}
            for abi,exe in hosts.items():
                p=subprocess.run([str(exe),str(binaries[abi])],capture_output=True,text=True,timeout=30)
                if p.returncode or p.stderr:raise ValueError("Diagnostic query failed: "+p.stderr)
                query[abi]=parse(p.stdout,abi,len(case.outputs))
                query[abi]["binary_sha256"]=sha256(binaries[abi].read_bytes()).hexdigest()
            rows.append({"selection":list(selection),"receipt_identity":receipt["identity"],"query":query})
        return {"scope":"owned existing DPF diagnostic capability query only; no unsupported audio call",
                "prior_sha256":ABI_SHA,"dpf_revision":builder.DPF_REV,"source_sha256":sha256(SOURCE.read_bytes()).hexdigest(),
                "hosts":{k:sha256(v.read_bytes()).hexdigest() for k,v in hosts.items()},"rows":rows}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for a in ("dpf","root","prior"):p.add_argument("--"+a,type=Path,required=True)
    a=p.parse_args();r=run(a.dpf,a.root,a.prior);print(json.dumps(r,indent=2,allow_nan=False))
