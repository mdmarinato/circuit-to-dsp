"""Actual raw CLAP/VST3 fan-out with frozen exact-bit output policy."""
import argparse
import json
from pathlib import Path
import subprocess

import numpy as np

from scripts import build_native_shared_bits_plugin as builder
from scripts import check_native_shared_bits_policy as shared_bits
from scripts import check_native_holdout_bits as bits
from scripts import check_native_holdout_spectral_attribution as attribution
from scripts import check_native_holdout_output_feedback as output
from scripts import check_native_bits_policy as policy
from scripts import check_native_shared_observations as shared
from scripts import check_native_diagnostic_plugin as abi
from scripts import check_native_callback_resources as guard
from scripts import check_native_spectral_dynamics as spectral
from scripts import check_native_polyphase_host as native
from scripts import check_nominal_rate_fidelity as rates
from scripts import check_oversampled_host_fidelity as direct

PRIOR_SHA="805546ef175837394b2e1849405429ec49939d4e4beaff83928636e18907d28c"


def prior_map(development,reference,old,tail,bit_path,wider,prior):
    raw=attribution.exact_report(prior,PRIOR_SHA)
    if raw["status"]!="measured" or len(raw["rows"])!=28:
        raise ValueError("Frozen shared report incomplete.")
    all_refs=shared_bits.load_wider(development,reference,old,tail,bit_path,wider)
    by_name={r["network"]:r for r in raw["rows"]}
    if set(by_name)!={r[0].name for r in all_refs}:
        raise ValueError("Frozen shared population differs.")
    selections={}
    for selection in builder.SELECTIONS:
        name,rate,mode=selection
        case,w,original,alt,ext=next(r for r in all_refs if r[0].name==name)
        row=by_name[name]
        if row["status"]!="measured" or row["selection"]!=[rate,mode] or w["selection"]!=[rate,mode]:
            raise ValueError("Frozen shared selection differs.")
        selections[selection]=(row["strategies"]["policy"],w,original,alt,ext)
    return selections


def numerical(y,js,kind,case,obs,rate,mode,f,refs):
    row=output.candidate_metrics(y.astype(float),js,
        "impulse" if kind in ("impulse","extended") else "nonimpulse",
        case,obs,{"rate":rate,"mode":mode},refs,f)
    if kind.startswith("multitone"):
        measured=spectral.coherent(y)
        spectra={k:spectral.coherent(v) for k,v in js.items()}
        if min(abs(measured))<=1e-12 or any(min(abs(s))<=1e-12 for s in spectra.values()):
            row.update(coherent_ok=False,original_coherent_ok=False,coherent_reason="Insufficient nonzero coherent transfer.")
        else:
            metric={k:rates.errors(measured,v) for k,v in spectra.items()}
            row.update(coherent_errors=metric,
                coherent_ok=all(rates.within_implementation_limits(metric[k]) for k in ("C","S")),
                original_coherent_ok=all(rates.within_implementation_limits(metric[k]) for k in ("C","J")))
    return row


def gate(row,prefix):
    coherence="coherent_ok" if prefix=="diagnostic" else "original_coherent_ok"
    return bool(row[prefix+"_waveform_ok"] and row.get(prefix+"_frequency_ok",True)
                and row.get("nominal_ok",True) and row.get(coherence,True))


def expected_js_hashes(original,alt,ext,i,kind):
    if kind=="extended":return {k:ext["outputs"][i]["raw_hashes"][k] for k in ("C","J","S")}
    if kind not in ("impulse","nonimpulse"):return None
    o=original["outputs"][i]
    old=o["result"] if alt else o["original"]["result"]
    stable=alt["outputs"][i]["stimuli"] if alt else o["alternative"]
    return {"C":old[kind]["js_sha256"],"J":old[kind]["original_js_sha256"],
            "S":next(s["S_sha256"] for s in stable if s["stimulus"]==kind)}


def measure(selection,binaries,receipt,hosts,lib,prior):
    shared_prior,wider,original,alt,ext=prior
    case,source,_,_,_=builder.owned_sources(selection)
    _,rate,mode=selection;count=len(case.outputs);factor=rate//48000
    x_all=abi.stimuli(1)
    if ext:
        a=np.zeros((1,32768),dtype="<f4");a[0,0]=1.;x_all["extended"]=a
    expected={};js_refs={};standalone={};f,refs,ratios=direct.nominal_reference(case)
    if max(ratios.values())>1:raise ValueError("Nominal reference refused.")
    with native.native_executable(source,rate,harness=shared_bits.shared_bit_harness(factor,count,"policy")) as (exe,identity):
        if identity!=shared_prior["identity"] or any(receipt["files"][r]!=identity[k] for r,k in (
            ("Circuit.vult","source_sha256"),("circuit.cpp","generated_cpp_sha256"),("circuit.h","generated_header_sha256"))):
            raise ValueError("Shared binary kernel differs from frozen standalone.")
        for kind,x in x_all.items():
            xx=x[0].astype(float)
            captured=shared_bits.capture(exe,xx,factor,count)
            c,ch=shared.shared_js_render(source,xx,factor,count)
            ys=[];js_refs[kind]=[];standalone[kind]={}
            for i,o in enumerate(case.outputs):
                a,d,e,b=captured[i]
                prior_record=shared_prior["outputs"][i]
                if prior_record["output"]!=o:raise ValueError("Frozen lane order differs.")
                v=policy.choice(o,"policy")
                bits.require_replay(v,d,b)
                old=prior_record["stimuli"].get(kind)
                wit=policy.compare_witness(a,d,e,b,old["witnesses"] if old else None)
                stable_src=policy.independent.reference_source(case,o,rate) if alt else policy.holdout.reference_source(case,o,rate,mode)
                s,_=native.js_render(stable_src,xx,factor)
                j,_=native.js_render(rates.diagnostic_source(case,o,rate,mode),xx,factor)
                js={"C":c[i],"J":j,"S":s}
                hashes={k:direct.trace_hash(v) for k,v in js.items()}
                frozen=expected_js_hashes(original,alt,ext,i,kind)
                if frozen and (hashes!=frozen or old["candidate_sha256"]!=hashes["C"]):
                    raise ValueError("Frozen reference identity differs.")
                ys.append(np.asarray(b,dtype=np.uint32).view(np.float32))
                js_refs[kind].append(js)
                standalone[kind][o]={"witnesses":wit,"reference_sha256":hashes,"js_compiler_sha256":ch,
                                    "historical_witness":old is not None}
            expected[kind]=np.stack(ys).astype("<f4")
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
                cmd=[str(hosts[format_]),str(binaries[format_]),str(sr),"1",str(part),str(delay),str(int(ip)),op,str(count)]
                p=subprocess.run(cmd,input=abi.float_bytes(x),env=guard.environment(lib),capture_output=True,timeout=60)
                if p.returncode:raise ValueError("Raw ABI exit "+str(p.returncode)+": "+p.stderr.decode(errors="replace"))
                guards,cost=guard.parse_host(p.stderr.decode(errors="replace"),x.shape[1],part,op,format_)
                if len(p.stdout)!=count*x.shape[1]*4:raise ValueError("Incomplete fan-out frames.")
                y=np.frombuffer(p.stdout,dtype="<f4").reshape(count,x.shape[1])
                if not np.isfinite(y).all():raise ValueError("Nonfinite fan-out output.")
                equal=p.stdout==abi.float_bytes(target)
                clean=all(not any(g["calls"].values()) and g["mode_changes"]==0 for g in guards.values())
                row.update(status="measured",actual_sha256=abi.digest(p.stdout),bit_equal=equal,
                    lane_bits_sha256={o:bits.bits_hash(y[i].view("<u4")) for i,o in enumerate(case.outputs)},
                    guard=guards,latency_verified=delay,abi_qualified=bool(equal and clean))
                if sr==48000:
                    metrics={}
                    for i,o in enumerate(case.outputs):
                        m=numerical(y[i],js_refs[kind][i],kind,case,o,rate,mode,f,refs)
                        if kind in ("impulse","nonimpulse","extended"):
                            old=wider["outputs"][i]["variants"][policy.choice(o,"policy")]["stimuli"][kind]
                            if m!=old["exact"] or row["lane_bits_sha256"][o]!=old["witnesses"]["bits_le_sha256"]:
                                raise ValueError("Historical exact-bit metrics or bits differ.")
                            m["frozen_precision_ok"]=old["frozen_precision_ok"]
                        m["qualified"]=bool(gate(m,"diagnostic") and m.get("frozen_precision_ok",True))
                        m["original_reference_qualified"]=bool(gate(m,"original") and m.get("frozen_precision_ok",True))
                        metrics[o]=m
                    row["numeric"]=metrics
                    row["qualified"]=bool(row["abi_qualified"] and all(m["qualified"] for m in metrics.values()))
                    row["original_reference_qualified"]=bool(row["abi_qualified"] and all(m["original_reference_qualified"] for m in metrics.values()))
                else:row["qualified"]=row["abi_qualified"]
                timing.append({"selection":list(selection),**{k:row[k] for k in ("abi","stimulus","host_rate","partition","first_output_alias","operation")},**cost})
            except (ValueError,OSError,subprocess.SubprocessError) as exc:
                row.update(status="refused",reason=str(exc),abi_qualified=False,qualified=False)
            rows.append(row)
    return {"selection":list(selection),"output_order":list(case.outputs),"receipt":receipt,
            "standalone":standalone,"historical_scalar_qualified":shared_prior["scalar_qualified"],
            "historical_extended_qualified":shared_prior["scalar_extended_qualified"],"attempts":rows,
            "status":"measured" if all(r["status"]=="measured" for r in rows) else "incomplete",
            "abi_qualified":all(r["abi_qualified"] for r in rows),
            "qualified":all(r["qualified"] for r in rows)},timing


def run(root,dpf,development,reference,old,tail,bit_path,wider,prior,repeat=False):
    root=Path(root).resolve();dpf=Path(dpf).resolve();root.mkdir(parents=True,exist_ok=False)
    previous=prior_map(development,reference,old,tail,bit_path,wider,prior)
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
                row,cost=measure(selection,binaries,receipt,hosts,lib,previous[selection])
                rows.append(row);timing.extend(cost)
            except (ValueError,OSError,subprocess.SubprocessError) as exc:
                rows.append({"selection":list(selection),"status":"blocked","reason":str(exc),"abi_qualified":False,"qualified":False})
        return {"scope":"shared exact-bit diagnostic plugin raw ABI only","prior_sha256":PRIOR_SHA,"controls":witness,
                "guard_sha256":abi.digest(lib.read_bytes()),"hosts":{name:abi.digest(p.read_bytes()) for name,p in hosts.items()},
                "status":"measured" if all(r["status"]=="measured" for r in rows) else "incomplete",
                "abi_qualified":all(r["abi_qualified"] for r in rows),"qualified":all(r["qualified"] for r in rows),"variants":rows},timing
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
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ("dpf","out","development","reference","old","tail","bits","wider","prior"):p.add_argument("--"+arg,type=Path,required=True)
    p.add_argument("--repeat",action="store_true");a=p.parse_args()
    r=run(a.out,a.dpf,a.development,a.reference,a.old,a.tail,a.bits,a.wider,a.prior,a.repeat)
    print("abi qualified",r["abi_qualified"],"all numeric qualified",r["qualified"],"variants",len(r["variants"]))
    raise SystemExit(0 if r["abi_qualified"] else 1)
