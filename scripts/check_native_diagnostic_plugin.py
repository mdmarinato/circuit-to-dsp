"""Build and check the fixed diagnostic-only native CLAP and VST3 matrix."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import platform
import subprocess

import numpy as np

from scripts import build_native_diagnostic_plugin as builder
from scripts import check_native_polyphase_host as native
from scripts import check_native_quantization_feedback as feedback
from scripts import check_native_spectral_dynamics as spectral
from scripts import check_nominal_rate_fidelity as rates
from scripts import check_oversampled_host_fidelity as direct

ROOT = Path(__file__).resolve().parents[1]
ABIS = ("clap", "vst3")
RATES = (48000, 44100, 96000, 192000)
PARTITIONS = ((1,False),(0,True),(257,False))
MAX_WAVEFORM = native.NATIVE_WAVEFORM_V


def digest(data):
    return sha256(data).hexdigest()


def float_bytes(x):
    return np.ascontiguousarray(x, dtype="<f4").tobytes()


def compile_hosts(dpf, root):
    hosts={}
    for abi in ABIS:
        source=ROOT/"plugins"/f"render_diagnostic_{abi}.cpp"
        exe=root/f"host-{abi}"
        include=dpf if abi=="clap" else dpf/"distrho/src"
        subprocess.run(["g++","-O2","-std=c++17","-Wall","-Wextra","-Werror","-I",str(include),
                        str(source),"-ldl","-o",str(exe)],check=True,timeout=90)
        hosts[abi]=exe
    return hosts


def validate_owned_receipt(selection, folder, receipt):
    """Validate only a receipt returned by our fresh build in this run."""
    source,host,identity,name=builder.owned_sources(selection)
    if (receipt["selection"]!=list(selection) or receipt["identity"]!=identity or
        receipt["name"]!=name or receipt["scope"]!="diagnostic only" or
        receipt["wrapper_schema"]!=builder.WRAPPER_SCHEMA or receipt["dpf_revision"]!=builder.DPF_REV):
        raise ValueError("Unexpected build identity.")
    for rel,hash_ in receipt["files"].items():
        p=folder/rel
        if not p.is_file() or p.is_symlink() or not p.resolve().is_relative_to(folder.resolve()):
            raise ValueError("Unowned or missing recorded artifact.")
        if digest(p.read_bytes())!=hash_:
            raise ValueError("Build receipt hash mismatch: "+rel)
    if (digest(source.encode())!=receipt["files"]["Circuit.vult"] or
        digest(host.encode())!=receipt["files"]["Host.hpp"]):
        raise ValueError("Plugin source differs from standalone host.")
    binaries={}
    for abi,pattern in (("clap","*.clap"),("vst3","*.so")):
        matches=sorted((folder/"bin").rglob(pattern))
        if len(matches)!=1 or matches[0].stem!=name or str(matches[0].relative_to(folder)) not in receipt["files"]:
            raise ValueError("Expected one owned binary for "+abi)
        binaries[abi]=matches[0]
    return binaries


def read_host_result(host,binary,x,rate,partition,inplace,latency,operation):
    result=subprocess.run([str(host),str(binary),str(rate),str(len(x)),str(partition),
                            str(latency),str(int(inplace)),operation],
                           input=float_bytes(x),capture_output=True,timeout=60)
    err=result.stderr.decode("utf-8",errors="replace").splitlines()
    costs=[s for s in err if s.startswith("cost ")]
    diagnostics=[s for s in err if not s.startswith("cost ")]
    if result.returncode or diagnostics or len(costs)!=1:
        raise ValueError("Raw callback failed: "+str(result.returncode)+" "+"; ".join(diagnostics))
    try:
        _,calls,frames,ns=costs[0].split()
        cost={"calls":int(calls),"frames":int(frames),"callback_ns":int(ns)}
    except (ValueError,TypeError) as exc:
        raise ValueError("Malformed callback cost.") from exc
    repeats={"fresh":1,"reset":2,"cycle":5}[operation]
    if cost["calls"]<=0 or cost["frames"]!=x.shape[1]*repeats or cost["callback_ns"]<0:
        raise ValueError("Invalid callback cost or frame count.")
    if len(result.stdout)!=x.size*4:
        raise ValueError("Incomplete raw output.")
    y=np.frombuffer(result.stdout,dtype="<f4").reshape(x.shape)
    if not np.isfinite(y).all():
        raise ValueError("Nonfinite raw output.")
    return y,cost


def stimuli(channels):
    impulse=np.zeros(direct.IMPULSE_SAMPLES);impulse[0]=1.
    base=direct.series_nonimpulse_stimulus()
    canonical={"impulse":impulse,"nonimpulse":base,"multitone_0.8":spectral.stimulus(.8),
               "multitone_0.08":spectral.stimulus(.08)}
    result={}
    for name,x in canonical.items():
        if channels==1:
            result[name]=np.asarray([x],dtype="<f4")
        else:
            second=-.25*x if name=="impulse" else -.25*np.roll(x,13)
            result[name]=np.asarray([x,second],dtype="<f4")
    if channels==2:
        result.update({"silent_left":np.asarray([np.zeros_like(base),base],dtype="<f4"),
                       "silent_right":np.asarray([base,np.zeros_like(base)],dtype="<f4"),
                       "swapped":result["nonimpulse"][::-1].copy()})
    return result


def numeric_metrics(y,js,kind,case,output,factor,mode):
    difference=np.asarray(y,dtype=float)-js
    peak=float(np.max(abs(difference)))
    row={"max_waveform_v":peak,"waveform_ok":peak<=MAX_WAVEFORM}
    if kind=="impulse":
        f,_,_=direct.nominal_reference(case)
        theory=direct.multirate_theory(case,output,f,factor,mode)
        by_channel=[]
        for c,trace in enumerate(y):
            # The second impulse has precisely -1/4 input amplitude.
            scale=1. if c==0 else -.25
            e=rates.errors(direct.dtft(trace,f,direct.BASE_RATE),theory*scale)
            tail=float(np.max(abs(trace[-256:])))
            by_channel.append({**e,"tail":tail,"pass":rates.within_implementation_limits(e) and tail<=direct.TAIL_LIMIT})
        row["frequency_by_channel"]=by_channel
        row["frequency_ok"]=all(z["pass"] for z in by_channel)
    elif kind.startswith("multitone"):
        by_channel=[]
        for trace,reference in zip(y,js,strict=True):
            actual=spectral.coherent(trace);expected=spectral.coherent(reference)
            if np.min(abs(expected))<=1e-12 or np.min(abs(actual))<=1e-12:
                raise ValueError("Insufficient coherent transfer.")
            e=direct.errors(actual,expected)
            by_channel.append({**e,"pass":e["max_gain_db"]<=.001 and e["max_phase_deg"]<=.01})
        row["frequency_by_channel"]=by_channel
        row["frequency_ok"]=all(z["pass"] for z in by_channel)
    else:
        row["frequency_ok"]=True
    if kind=="silent_left" or kind=="silent_right":
        silent=0 if kind=="silent_left" else 1
        row["silent_channel_zero"]=bool(np.all(y[silent]==0))
    row["pass"]=bool(row["waveform_ok"] and row["frequency_ok"] and row.get("silent_channel_zero",True))
    return row


def baseline_identity(case,output,rate,mode,src,original,prior,receipt,exe,identity):
    if (identity!=prior["identity"] or
        identity["source_sha256"]!=receipt["files"]["Circuit.vult"] or
        identity["generated_cpp_sha256"]!=receipt["files"]["circuit.cpp"] or
        identity["generated_header_sha256"]!=receipt["files"]["circuit.h"]):
        raise ValueError("Standalone source or generated kernel identity mismatch.")
    f=rate//direct.BASE_RATE
    impulse=np.zeros(direct.IMPULSE_SAMPLES);impulse[0]=1.
    check={}
    for key,x in (("impulse",impulse),("nonimpulse",direct.series_nonimpulse_stimulus())):
        y=native.native_render(exe,x);js,_=native.js_render(original,x,f)
        candidate,hash_=native.js_render(src,x,f)
        check[key]=(direct.trace_hash(y)==prior[key]["native_sha256"] and
                    direct.trace_hash(js)==prior[key]["original_js_sha256"] and
                    direct.trace_hash(candidate)==prior[key]["js_sha256"] and hash_==prior["js_compiler_sha256"])
    if not all(check.values()):
        raise ValueError("Frozen native/JS baseline not reproduced.")
    return check


def check_selection(selection,binaries,receipt,hosts,prior):
    family,output,rate,mode,channels=selection
    case=next(c for c in rates.population() if c.family==family and c.draw==0)
    src=feedback.shaped_source(case,output,rate,mode,"all")
    original=rates.diagnostic_source(case,output,rate,mode)
    factor=rate//direct.BASE_RATE
    delay=0 if factor==1 else 64
    named=stimuli(channels)
    expected={};js_outputs={};compiler_hashes={}
    with feedback.factory("all")(src,rate) as (exe,identity):
        baseline=baseline_identity(case,output,rate,mode,src,original,prior,receipt,exe,identity)
        for kind,x in named.items():
            expected[kind]=np.stack([native.native_render(exe,v).astype("<f4") for v in x])
            refs=[native.js_render(original,v.astype(float),factor) for v in x]
            js_outputs[kind]=np.stack([r[0] for r in refs])
            compiler_hashes[kind]=[r[1] for r in refs]
    attempts=[];timings=[]
    # Full traces on each ABI and partition, plus nonimpulse lifecycle/bypass witnesses.
    for abi in ABIS:
        specs=[(kind,48000,part,ip,"fresh") for kind in named for part,ip in PARTITIONS]
        specs += [("nonimpulse",48000,0,True,"cycle"),("nonimpulse",48000,0,False,"reset"),
                  ("nonimpulse",48000,257,False,"fresh")]
        specs += [("nonimpulse",r,p,ip,"fresh") for r in RATES[1:] for p,ip in ((1,False),(257,True))]
        for kind,host_rate,part,ip,operation in specs:
            x=named[kind]
            expected_y=expected[kind] if host_rate==48000 else x
            expected_delay=delay if host_rate==48000 else 0
            row={"abi":abi,"stimulus":kind,"host_rate":host_rate,"partition":part,"inplace":ip,
                 "operation":operation,"expected_latency":expected_delay,"frames":int(x.shape[1]),
                 "input_sha256":digest(float_bytes(x)),"reference_sha256":digest(float_bytes(expected_y))}
            try:
                y,cost=read_host_result(hosts[abi],binaries[abi],x,host_rate,part,ip,expected_delay,operation)
                equal=float_bytes(y)==float_bytes(expected_y)
                result={"actual_sha256":digest(float_bytes(y)),"bit_equal":equal,"latency_verified":expected_delay}
                if host_rate==48000:
                    result["numeric"]=numeric_metrics(y,js_outputs[kind],kind,case,output,factor,mode)
                    result["js_compiler_sha256"]=compiler_hashes[kind]
                result["pass"]=bool(equal and result.get("numeric",{}).get("pass",True))
                row.update(result,status="measured")
                timings.append({"selection":list(selection),**{k:row[k] for k in ("abi","stimulus","host_rate","partition","inplace","operation")},**cost})
            except (ValueError,OSError,subprocess.SubprocessError) as exc:
                row.update(status="refused",reason=str(exc))
                row["pass"]=False
            attempts.append(row)
    return {"selection":list(selection),"status":"measured","receipt":receipt,"baseline":baseline,
            "standalone_identity":identity,"attempts":attempts,"qualified":all(a["pass"] for a in attempts)},timings


def run(root,dpf,prior_file,repeat=False):
    root=Path(root).resolve();dpf=Path(dpf).resolve()
    root.mkdir(parents=True,exist_ok=False)
    prior=spectral.prior_map(prior_file)
    hosts=compile_hosts(dpf,root)
    built=[]
    for i,selection in enumerate(builder.SELECTIONS):
        folder=root/f"i{i}"
        try:
            receipt=builder.build(selection,dpf,folder)
            binaries=validate_owned_receipt(selection,folder,receipt)
            built.append((selection,binaries,receipt))
        except (ValueError,OSError,subprocess.SubprocessError) as exc:
            built.append((selection,None,{"scope":"diagnostic only","error":str(exc)}))
    def measure():
        rows=[];timing=[]
        for selection,binaries,receipt in built:
            if binaries is None:
                rows.append({"selection":list(selection),"status":"blocked","reason":receipt["error"],"qualified":False})
                continue
            try:
                row,cost=check_selection(selection,binaries,receipt,hosts,prior[selection[:4]]["alternatives"]["all"])
                rows.append(row);timing.extend(cost)
            except (ValueError,OSError,subprocess.SubprocessError) as exc:
                rows.append({"selection":list(selection),"status":"blocked","reason":str(exc),"qualified":False})
        report={"scope":"diagnostic native ABI only; not production or DAW","prior_sha256":spectral.PRIOR_SHA,
                "host_sha256":{abi:digest(p.read_bytes()) for abi,p in hosts.items()},
                "status":"measured" if all(r["status"]=="measured" for r in rows) else "incomplete",
                "qualified":all(r["qualified"] for r in rows),"variants":rows}
        return report,timing
    report,first=measure()
    (root/"qualification.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    if repeat:
        second,second_cost=measure()
        (root/"qualification-repeat.json").write_text(json.dumps(second,indent=2,allow_nan=False)+"\n")
        if second!=report:
            raise ValueError("Repeat raw report mismatch.")
    else:
        second_cost=[]
    (root/"callback-cost.json").write_text(json.dumps({"scope":"local host measured process-call wall time, includes timer and dispatch overhead",
          "machine":platform.platform(),"processor":platform.machine(),"compiler":subprocess.check_output(["g++","--version"],text=True).splitlines()[0],
          "first":first,"repeat":second_cost},indent=2)+"\n")
    return report


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--dpf",required=True,type=Path)
    p.add_argument("--out",required=True,type=Path);p.add_argument("--prior",required=True,type=Path);p.add_argument("--repeat",action="store_true")
    a=p.parse_args();report=run(a.out,a.dpf,a.prior,a.repeat)
    print("qualified",report["qualified"],"variants",len(report["variants"]))
    raise SystemExit(0 if report["qualified"] else 1)


if __name__=="__main__":
    main()
