"""Raw diagnostic ABI fan-out matrix with the bounded resource guard."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

import numpy as np

from scripts import build_native_shared_plugin as builder
from scripts import check_native_shared_observations as shared
from scripts import check_native_diagnostic_plugin as abi
from scripts import check_native_callback_resources as guard
from scripts import check_native_independent_reference as independent
from scripts import check_native_polyphase_host as native
from scripts import check_native_spectral_dynamics as spectral
from scripts import check_nominal_rate_fidelity as rates
from scripts import check_oversampled_host_fidelity as direct
from scripts import check_polyphase_host_fidelity as poly

PRIOR_SHA="ec1af8d5977b4376ed9aced7da7905cc1b29709ad01e7d240ed9a9ec6c4f22f2"


def prior_map(path):
    raw=Path(path).read_bytes()
    if sha256(raw).hexdigest()!=PRIOR_SHA:
        raise ValueError("Expected exact checkpoint 129 shared report.")
    data=json.loads(raw);rows={n["network"]:n for n in data["networks"]}
    if data["status"]!="measured" or not data["qualified"] or len(rows)!=15:
        raise ValueError("Frozen shared cohort incomplete.")
    return rows


def numerical(y,reference,kind,case,out,rate,frequencies,nominal):
    peak=poly.peak(y,reference)
    row={"max_waveform_v":peak,"waveform_ok":peak<=native.NATIVE_WAVEFORM_V}
    if kind=="impulse":
        fact=rate//48000
        response=direct.dtft(y,frequencies,48000)
        theory=direct.multirate_theory(case,out,frequencies,fact,"ordinary")
        row["frequency_error"]=rates.errors(response,theory)
        row["tail"]=float(np.max(abs(y[-256:])))
        row["nominal_error"]=rates.nominal_metrics(frequencies,response*direct.alignment(frequencies,fact),nominal)
        row["frequency_ok"]=bool(rates.within_implementation_limits(row["frequency_error"]) and row["tail"]<=direct.TAIL_LIMIT and
                                 row["nominal_error"]["max_gain_db"]<=rates.BAND_LIMIT[0] and row["nominal_error"]["max_phase_deg"]<=rates.BAND_LIMIT[1])
    elif kind.startswith("multitone"):
        yspec=spectral.coherent(y);refspec=spectral.coherent(reference)
        if min(abs(yspec))<=1e-12 or min(abs(refspec))<=1e-12:
            raise ValueError("Insufficient coherent transfer.")
        row["frequency_error"]=direct.errors(yspec,refspec)
        row["frequency_ok"]=bool(row["frequency_error"]["max_gain_db"]<=.001 and row["frequency_error"]["max_phase_deg"]<=.01)
    else:row["frequency_ok"]=True
    row["qualified"]=bool(row["waveform_ok"] and row["frequency_ok"])
    return row


def measure(selection,binaries,receipt,hosts,lib,prior):
    case,source,_,_,_=builder.owned_sources(selection);rate=selection[1];count=len(case.outputs);factor=rate//48000
    x_all=abi.stimuli(1)
    expected={};js_refs={};f,refs,ratios=direct.nominal_reference(case)
    if max(ratios.values())>1:raise ValueError("Nominal reference refused.")
    with native.native_executable(source,rate,harness=shared.shared_harness(factor,count)) as (exe,identity):
        if identity!=prior["identity"] or receipt["files"]["Circuit.vult"]!=identity["source_sha256"] or receipt["files"]["circuit.cpp"]!=identity["generated_cpp_sha256"] or receipt["files"]["circuit.h"]!=identity["generated_header_sha256"]:
            raise ValueError("Shared binary kernel differs from standalone.")
        for kind,x in x_all.items():
            y=shared.shared_native_render(exe,x[0],count,factor)
            if kind in ("impulse","nonimpulse"):
                for c,out in enumerate(case.outputs):
                    old=next(o for o in prior["outputs"] if o["output"]==out)
                    if direct.trace_hash(y[c])!=old["raw"][kind]["native_sha256"]:
                        raise ValueError("Exact shared standalone trace differs.")
            expected[kind]=np.asarray(y,dtype="<f4")
            js_refs[kind]=np.stack([native.js_render(independent.reference_source(case,o,rate),x[0].astype(float),factor)[0] for o in case.outputs])
    rows=[];timing=[]
    for format_ in abi.ABIS:
        specs=[(kind,48000,part,ip,"fresh") for kind in x_all for part,ip in abi.PARTITIONS]
        specs += [("nonimpulse",48000,0,True,"cycle"),("nonimpulse",48000,0,False,"reset"),("nonimpulse",48000,257,False,"fresh")]
        specs += [("nonimpulse",r,p,ip,"fresh") for r in abi.RATES[1:] for p,ip in ((1,False),(257,True))]
        for kind,sr,part,ip,op in specs:
            x=x_all[kind];delay=64 if sr==48000 else 0
            target=expected[kind] if sr==48000 else np.vstack([x,np.zeros((count-1,x.shape[1]),dtype="<f4")])
            row={"abi":format_,"stimulus":kind,"host_rate":sr,"partition":part,"first_output_alias":ip,"operation":op,
                 "frames":int(x.shape[1]),"latency":delay,"input_sha256":abi.digest(abi.float_bytes(x)),
                 "reference_sha256":abi.digest(abi.float_bytes(target))}
            try:
                command=[str(hosts[format_]),str(binaries[format_]),str(sr),"1",str(part),str(delay),str(int(ip)),op,str(count)]
                p=subprocess.run(command,input=abi.float_bytes(x),env=guard.environment(lib),capture_output=True,timeout=60)
                if p.returncode:
                    raise ValueError("Raw ABI exit "+str(p.returncode)+": "+p.stderr.decode(errors="replace"))
                guards,cost=guard.parse_host(p.stderr.decode(errors="replace"),x.shape[1],part,op,format_)
                if len(p.stdout)!=count*x.shape[1]*4:
                    raise ValueError("Incomplete fan-out frames.")
                y=np.frombuffer(p.stdout,dtype="<f4").reshape(count,x.shape[1])
                if not np.isfinite(y).all():raise ValueError("Nonfinite fan-out output.")
                equal=p.stdout==abi.float_bytes(target)
                clean=all(not any(g["calls"].values()) and g["mode_changes"]==0 for g in guards.values())
                row.update(status="measured",actual_sha256=abi.digest(p.stdout),bit_equal=equal,
                           guard=guards,latency_verified=delay)
                if sr==48000:
                    metrics=[numerical(y[i],js_refs[kind][i],kind,case,o,rate,f,refs[o]) for i,o in enumerate(case.outputs)]
                    row["numeric"]={o:m for o,m in zip(case.outputs,metrics,strict=True)}
                    row["qualified"]=bool(equal and clean and all(m["qualified"] for m in metrics))
                else:
                    row["qualified"]=bool(equal and clean)
                timing.append({"selection":list(selection),**{k:row[k] for k in ("abi","stimulus","host_rate","partition","first_output_alias","operation")},**cost})
            except (ValueError,OSError,subprocess.SubprocessError) as exc:
                row.update(status="refused",reason=str(exc),qualified=False)
            rows.append(row)
    return {"selection":list(selection),"output_order":list(case.outputs),"receipt":receipt,"attempts":rows,
            "status":"measured","qualified":all(r["qualified"] for r in rows)},timing


def run(root,dpf,prior_file,repeat=False):
    root=Path(root).resolve();dpf=Path(dpf).resolve();root.mkdir(parents=True,exist_ok=False)
    prior=prior_map(prior_file)
    lib,control=guard.compile_guard(root);witness=guard.controls(lib,control);hosts=abi.compile_hosts(dpf,root)
    built=[]
    for i,selection in enumerate(builder.SELECTIONS):
        folder=root/f"i{i}"
        try:
            receipt=builder.build(selection,dpf,folder);binaries=builder.validate(selection,folder,receipt)
            built.append((selection,binaries,receipt,None))
        except (ValueError,OSError,subprocess.SubprocessError) as exc:
            built.append((selection,None,None,str(exc)))
    def one():
        rows=[];timing=[]
        for selection,binaries,receipt,error in built:
            try:
                if error:raise ValueError(error)
                row,cost=measure(selection,binaries,receipt,hosts,lib,prior[selection[0]])
                rows.append(row);timing.extend(cost)
            except (ValueError,OSError,subprocess.SubprocessError) as exc:
                rows.append({"selection":list(selection),"status":"blocked","reason":str(exc),"qualified":False})
        return {"scope":"shared mono-input multi-observation raw ABI only","prior_sha256":PRIOR_SHA,"controls":witness,
                "guard_sha256":abi.digest(lib.read_bytes()),"hosts":{name:abi.digest(p.read_bytes()) for name,p in hosts.items()},
                "status":"measured" if all(r["status"]=="measured" for r in rows) else "incomplete",
                "qualified":all(r["qualified"] for r in rows),"variants":rows},timing
    report,cost=one()
    (root/"qualification.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    repeat_cost=[]
    if repeat:
        second,repeat_cost=one()
        (root/"qualification-repeat.json").write_text(json.dumps(second,indent=2,allow_nan=False)+"\n")
        if second!=report:raise ValueError("Repeated raw fan-out report differs.")
    (root/"cost.json").write_text(json.dumps({"scope":"instrumented local callback time only","first":cost,"repeat":repeat_cost},indent=2)+"\n")
    return report


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--dpf",required=True,type=Path)
    p.add_argument("--out",required=True,type=Path);p.add_argument("--prior",required=True,type=Path);p.add_argument("--repeat",action="store_true")
    args=p.parse_args();report=run(args.out,args.dpf,args.prior,args.repeat)
    print("qualified",report["qualified"],"variants",len(report["variants"]))
    raise SystemExit(0 if report["qualified"] else 1)
