"""Bounded glibc/x86-64 callback allocation and caller MXCSR control audit."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import subprocess

from scripts import build_native_diagnostic_plugin as builder
from scripts import check_native_diagnostic_plugin as abi

ROOT=Path(__file__).resolve().parents[1]
PRIOR_SHA="ad30cf903ab47cab617de88e92b14adf2ecfef04ffb93d8baa5dd9eca0bd4d46"
APIS=("malloc","calloc","realloc","reallocarray","free","aligned_alloc","posix_memalign","memalign","valloc","pvalloc")
GUARD_MAGIC="0x43324731"


def prior_map(path):
    raw=Path(path).read_bytes()
    if sha256(raw).hexdigest()!=PRIOR_SHA:
        raise ValueError("Expected exact checkpoint 118 raw ABI receipt.")
    report=json.loads(raw)
    variants={tuple(v["selection"]):v for v in report["variants"]}
    if (report["status"]!="measured" or not report["qualified"] or
        set(variants)!=set(builder.SELECTIONS) or sum(len(v["attempts"]) for v in variants.values())!=228):
        raise ValueError("Incomplete frozen raw ABI population.")
    return variants


def compile_guard(root):
    if platform.system()!="Linux" or platform.machine()!="x86_64" or platform.libc_ver()[0]!="glibc":
        raise ValueError("Bounded guard requires Linux x86-64 glibc.")
    lib=root/"resource-guard.so";control=root/"resource-control"
    common=["gcc","-std=c11","-O2","-fno-builtin","-Wall","-Wextra","-Werror"]
    a=ROOT/"plugins"/"diagnostic_resource_interposer.c"
    b=ROOT/"plugins"/"check_diagnostic_resource_guard.c"
    subprocess.run(common+["-fPIC","-shared",str(a),"-ldl","-o",str(lib)],check=True,timeout=60)
    subprocess.run(common+[str(b),"-ldl","-o",str(control)],check=True,timeout=60)
    return lib,control


def environment(lib=None):
    env=os.environ.copy()
    env.pop("LD_PRELOAD",None)
    env["C2_DIAG_GUARD_REQUIRED"]="1"
    if lib is not None:env["LD_PRELOAD"]=str(lib)
    return env


def parse_controls(text):
    rows={}
    for line in text.splitlines():
        label,*words=line.split()
        nums=list(map(int,words))
        if label in rows or len(nums)!=2+len(APIS):
            raise ValueError("Malformed resource control.")
        rows[label]={"before":nums[0],"after":nums[1],"calls":dict(zip(APIS,nums[2:],strict=True))}
    if set(rows)!={"inactive","positive","mode"}:
        raise ValueError("Missing resource positive/inactive/mode control.")
    for key in ("inactive","mode"):
        if any(rows[key]["calls"].values()):raise ValueError("Inactive/mode control allocated.")
    for key in APIS:
        if rows["positive"]["calls"][key]<(7 if key=="free" else 1):
            raise ValueError("Allocator control not observed: "+key)
    if (rows["inactive"]["before"]!=rows["inactive"]["after"] or
        rows["positive"]["before"]!=rows["positive"]["after"] or rows["mode"]["before"]==rows["mode"]["after"]):
        raise ValueError("Control bit witness failed.")
    return rows


def controls(lib,exe):
    absent=subprocess.run([str(exe)],env=environment(),capture_output=True,text=True,timeout=15)
    if absent.returncode!=2 or "missing resource guard ABI" not in absent.stderr:
        raise ValueError("Missing interposer control did not refuse.")
    present=subprocess.run([str(exe)],env=environment(lib),check=True,capture_output=True,text=True,timeout=15)
    if present.stderr:
        raise ValueError("Guard positive control diagnostic: "+present.stderr)
    return {"missing_guard_refused":True,"witnesses":parse_controls(present.stdout)}


def expected_calls(frames,partition):
    if partition:
        return (frames+partition-1)//partition
    sizes=(1,7,31,257,512,19);remaining=frames;i=0
    while remaining>0:
        remaining-=sizes[i%len(sizes)];i+=1
    return i


def parse_host(stderr,frames,partition,operation,format_):
    cost=None;guards={}
    for line in stderr.splitlines():
        words=line.split()
        if words[:1]==["cost"] and len(words)==4 and cost is None:
            cost=dict(zip(("calls","frames","callback_ns"),map(int,words[1:]),strict=True))
        elif words[:1]==["guard"] and len(words)==8+len(APIS) and words[1] in ("process","reset") and words[1] not in guards:
            label=words[1];nums=list(map(int,words[2:]))
            guards[label]={**dict(zip(("callbacks","mode_changes","first_alloc_callback","first_mode_callback",
                                      "first_mode_before","first_mode_after"),nums[:6],strict=True)),
                           "calls":dict(zip(APIS,nums[6:],strict=True))}
        else:
            raise ValueError("Unexpected diagnostic: "+line)
    repeats={"fresh":1,"reset":2,"cycle":5}[operation]
    count=expected_calls(frames,partition)*repeats
    if cost is None or set(guards)!={"process","reset"} or cost["calls"]!=count or cost["frames"]!=frames*repeats or cost["callback_ns"]<0:
        raise ValueError("Missing or miscounted guarded process.")
    if guards["process"]["callbacks"]!=count or guards["reset"]["callbacks"]!=int(format_=="clap" and operation=="reset"):
        raise ValueError("Missing guarded callback.")
    for g in guards.values():
        values=[g["mode_changes"],g["first_alloc_callback"],g["first_mode_callback"],*g["calls"].values()]
        if min(values)<0 or g["mode_changes"]>g["callbacks"] or g["first_alloc_callback"]>g["callbacks"] or g["first_mode_callback"]>g["callbacks"]:
            raise ValueError("Invalid guarded counters.")
        if bool(g["first_alloc_callback"])!=any(g["calls"].values()) or bool(g["first_mode_callback"])!=bool(g["mode_changes"]):
            raise ValueError("Inconsistent first violation index.")
    return guards,cost


def check_row(row,x,host,binary,lib):
    output={k:row[k] for k in ("abi","stimulus","host_rate","partition","inplace","operation","frames",
                               "expected_latency","input_sha256","actual_sha256")}
    if not row["pass"] or abi.digest(abi.float_bytes(x))!=row["input_sha256"]:
        raise ValueError("Frozen input/control differs.")
    command=[str(host),str(binary),str(row["host_rate"]),str(len(x)),str(row["partition"]),
             str(row["expected_latency"]),str(int(row["inplace"])),row["operation"]]
    p=subprocess.run(command,input=abi.float_bytes(x),env=environment(lib),capture_output=True,timeout=60)
    if p.returncode:
        raise ValueError("Guarded raw ABI exit "+str(p.returncode)+": "+p.stderr.decode(errors="replace"))
    guards,cost=parse_host(p.stderr.decode(errors="replace"),row["frames"],row["partition"],row["operation"],row["abi"])
    identity=abi.digest(p.stdout)==row["actual_sha256"] and len(p.stdout)==x.size*4
    clean=all(not any(g["calls"].values()) and g["mode_changes"]==0 for g in guards.values())
    output.update(status="measured",trace_identity=identity,guard=guards,qualified=bool(identity and clean))
    return output,cost


def run(root,dpf,prior_file,repeat=False):
    root=Path(root).resolve();dpf=Path(dpf).resolve();root.mkdir(parents=True,exist_ok=False)
    frozen=prior_map(prior_file);lib,control=compile_guard(root);witness=controls(lib,control)
    hosts=abi.compile_hosts(dpf,root)
    built={}
    for index,selection in enumerate(builder.SELECTIONS):
        folder=root/f"i{index}"
        try:
            receipt=builder.build(selection,dpf,folder)
            modules=abi.validate_owned_receipt(selection,folder,receipt)
            if receipt!=frozen[selection]["receipt"]:
                raise ValueError("Fresh plugin build not byte-identical to frozen owned receipt.")
            built[selection]=(modules,receipt,None)
        except (ValueError,OSError,subprocess.SubprocessError) as exc:
            built[selection]=(None,None,str(exc))
    def measure():
        variants=[];timing=[]
        for selection in builder.SELECTIONS:
            modules,receipt,error=built[selection];x=abi.stimuli(selection[-1]);attempts=[]
            for row in frozen[selection]["attempts"]:
                try:
                    if error:raise ValueError(error)
                    got,cost=check_row(row,x[row["stimulus"]],hosts[row["abi"]],modules[row["abi"]],lib)
                    timings={"selection":list(selection),**{k:got[k] for k in ("abi","stimulus","host_rate","partition","inplace","operation")},**cost}
                    timing.append(timings)
                except (ValueError,OSError,subprocess.SubprocessError) as exc:
                    got={**{k:row[k] for k in ("abi","stimulus","host_rate","partition","inplace","operation","frames")},
                         "status":"blocked","qualified":False,"reason":str(exc)}
                attempts.append(got)
            variants.append({"selection":list(selection),"receipt_identical":receipt is not None,
                             "attempts":attempts,"qualified":all(a["qualified"] for a in attempts)})
        report={"scope":"local glibc exported allocators and caller MXCSR control, diagnostic ABI only",
                "prior_sha256":PRIOR_SHA,"guard_magic":GUARD_MAGIC,"allocator_apis":list(APIS),
                "compiler":subprocess.check_output(["gcc","--version"],text=True).splitlines()[0],
                "source_sha256":{p.name:abi.digest(p.read_bytes()) for p in
                    (ROOT/"plugins"/"diagnostic_resource_interposer.c",ROOT/"plugins"/"diagnostic_resource_guard.h",
                     ROOT/"plugins"/"check_diagnostic_resource_guard.c",ROOT/"plugins"/"diagnostic_host_io.hpp")},
                "guard_sha256":abi.digest(lib.read_bytes()),"control_sha256":abi.digest(control.read_bytes()),
                "host_sha256":{name:abi.digest(p.read_bytes()) for name,p in hosts.items()},
                "controls":witness,"variants":variants,"qualified":all(v["qualified"] for v in variants)}
        return report,timing
    first,timing=measure()
    (root/"resource-report.json").write_text(json.dumps(first,indent=2,allow_nan=False)+"\n")
    second_timing=[]
    if repeat:
        second,second_timing=measure()
        (root/"resource-repeat.json").write_text(json.dumps(second,indent=2,allow_nan=False)+"\n")
        if first!=second:raise ValueError("Repeat callback guard report differs.")
    (root/"guarded-timing.json").write_text(json.dumps({"scope":"instrumented, timing not a deadline proof",
                        "machine":platform.platform(),"first":timing,"repeat":second_timing},indent=2)+"\n")
    return first


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--dpf",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True);p.add_argument("--prior",type=Path,required=True);p.add_argument("--repeat",action="store_true")
    a=p.parse_args();report=run(a.out,a.dpf,a.prior,a.repeat)
    print("qualified",report["qualified"],"attempts",sum(len(v["attempts"]) for v in report["variants"]))
    raise SystemExit(0 if report["qualified"] else 1)


if __name__=="__main__":
    main()
