"""Separate actual binary32 output quantization from historical decimal transport."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess

import numpy as np

from scripts import check_native_holdout_output_feedback as output
from scripts import check_native_holdout_spectral_attribution as attribution
from scripts import check_native_adaptive_holdout as holdout
from scripts import check_native_inductor_spectral_attribution as spectral
from scripts import check_native_polyphase_host as native
from scripts import check_native_quantization_feedback as feedback
from scripts import check_nominal_rate_fidelity as rates
from scripts import check_oversampled_host_fidelity as direct
from scripts import check_polyphase_host_fidelity as poly

OUTPUT_SHA="712e62605b3fd24640f7bf026b0a2892462209ff3338d42d5358dd934f50f44f"


def bit_harness(mode,factor=8):
    body=output.output_harness(mode,factor)
    body=feedback.replace_once(body,"#include <cstring>","#include <cstring>\n#include <cstdint>\n#include <cinttypes>")
    return feedback.replace_once(body,'    std::printf("%.10g %.17g\\n",y,preout);',
        '    static_assert(sizeof(float)==sizeof(uint32_t), "Expected 32 bits");\n'
        '    uint32_t bits=0;\n    std::memcpy(&bits,&y,sizeof(bits));\n'
        '    std::printf("%.10g %.17g %08" PRIx32 "\\n",y,preout,bits);')


def decode_capture(raw,count):
    rows=raw.splitlines()
    if len(rows)!=count:raise ValueError("Scalar capture count changed.")
    decimals=[];pre=[];bits=[]
    for line in rows:
        fields=line.split()
        if len(fields)!=3 or re.fullmatch(r"[0-9a-f]{8}",fields[2]) is None:
            raise ValueError("Malformed scalar bits.")
        decimals.append(float(fields[0]));pre.append(float(fields[1]));bits.append(int(fields[2],16))
    a=np.asarray(decimals,dtype=np.float64);d=np.asarray(pre,dtype=np.float64)
    b=np.asarray(bits,dtype=np.uint32);e=b.view(np.float32).astype(np.float64)
    if not all(np.isfinite(v).all() for v in (a,d,e)):
        raise ValueError("Nonfinite scalar capture.")
    if not np.array_equal(a.astype(np.float32).view(np.uint32),b):
        raise ValueError("Decimal round-trip differs from actual bits.")
    return a,d,e,b


def capture(exe,x,blocks=None,reset=False):
    x=poly.finite_vector(x)
    if len(x)>32768:raise ValueError("Frozen scalar-bit capture too long.")
    sizes=direct.checked_blocks(len(x),blocks);tokens=[];offset=0
    for length in sizes:
        tokens.append("!" if reset else "|")
        tokens.extend(format(v,".17g") for v in x[offset:offset+length]);offset+=length
    raw=subprocess.check_output([str(exe)],input="\n".join(tokens)+"\n",text=True,timeout=60)
    return decode_capture(raw,len(x))


def require_replay(mode,d,b):
    if not np.array_equal(output.replay(mode,d).view(np.uint32),b):
        raise ValueError("Independent quantizer replay differs from actual bits.")


def corrupted_bits_control(mode,a,d,b):
    """Flip the least significant bit; both independent witnesses must detect it."""
    i=int(np.argmax(abs(a)));mutant=b.copy();mutant[i]^=np.uint32(1)
    decimal_refused=not np.array_equal(a.astype(np.float32).view(np.uint32),mutant)
    try:require_replay(mode,d,mutant)
    except ValueError:replay_refused=True
    else:replay_refused=False
    if not decimal_refused or not replay_refused:raise ValueError("Bit corruption escaped detection.")
    return {"index":i,"decimal_refused":decimal_refused,"replay_refused":replay_refused}


def bits_hash(bits):
    return sha256(np.asarray(bits,dtype="<u4").tobytes()).hexdigest()


def residual_metrics(a,d,e,theory,f):
    traces={"A":a,"D":d,"E":e,"E_minus_D":e-d,"A_minus_E":a-e}
    spectra={k:direct.dtft(v,f,direct.BASE_RATE) for k,v in traces.items()}
    total=spectra["A"]-spectra["D"]
    closure=float(np.max(abs(total-spectra["E_minus_D"]-spectra["A_minus_E"])/(1e-12+1e-8*abs(total))))
    if closure>1.:raise ValueError("Scalar transport spectral closure failed.")
    worst=[]
    for label in ("A","E"):
        _,gi,pi=spectral.metrics_with_frequencies(spectra[label],theory,f)
        for metric,i in (("gain",gi),("phase",pi)):
            differences={}
            for k,v in traces.items():
                independent=spectral.extended_dft(v,f[i])
                if independent is None:raise ValueError("Extended DFT precision unavailable.")
                differences[k]=float(abs(independent-spectra[k][i]))
            worst.append({"response":label,"metric":metric,"frequency_hz":float(f[i]),
                "theory":spectral.complex_pair(theory[i]),
                "spectra":{k:spectral.complex_pair(v[i]) for k,v in spectra.items()},
                "extended_dft_difference":differences})
    return {"closure_ratio":closure,"worst":worst,
            "peak_actual_quantization":poly.peak(e,d),"peak_decimal_transport":poly.peak(a,e)}


def exact_history(old,tail,attribution_path,output_path):
    source=output.prior_map(old,tail,attribution_path)
    raw=attribution.exact_report(output_path,OUTPUT_SHA)
    if raw["status"]!="measured" or raw["variants"]!=list(output.NTF) or len(raw["rows"])!=len(attribution.SPOTS):
        raise ValueError("Frozen output-filter population differs.")
    result={}
    for row,(name,obs,_,passed) in zip(raw["rows"],attribution.SPOTS,strict=True):
        if (row["network"],row["output"],row["prior_frequency_gate"])!=(name,obs,passed) or row["previous"]!=source[name,obs]["prior"] or row["status"]!="measured":
            raise ValueError("Frozen output-filter identity differs.")
        if [v["variant"] for v in row["variants"]]!=list(output.NTF) or any(v["status"]!="measured" for v in row["variants"]):
            raise ValueError("Frozen mode population differs.")
        result[name,obs]=(source[name,obs],row)
    return result


def measure(case,obs,source_prior,history):
    prior=source_prior["prior"];rate=prior["rate"];mode=prior["mode"];factor=rate//48000
    impulse=np.zeros(prior["samples"]);impulse[0]=1.
    xs={"impulse":impulse,"nonimpulse":direct.series_nonimpulse_stimulus()}
    source=feedback.shaped_source(case,obs,rate,mode,"all")
    sources={"C":source,"J":rates.diagnostic_source(case,obs,rate,mode),"S":holdout.reference_source(case,obs,rate,mode)}
    js={}
    for kind,x in xs.items():
        js[kind]={}
        for label,src in sources.items():
            trace,compiler=native.js_render(src,x,factor)
            if direct.trace_hash(trace)!=source_prior[kind][label] or (label=="C" and compiler!=prior["compiler"]):
                raise ValueError("Frozen compiled reference trace changed.")
            js[kind][label]=trace
    f,refs,ratios=direct.nominal_reference(case)
    if ratios[obs]>1:raise ValueError("Nominal reference refused.")
    theory=direct.multirate_theory(case,obs,f,factor,mode)
    result=[]
    for old in history["variants"]:
        variant=old["variant"];row={"variant":variant}
        try:
            with native.native_executable(source,rate,harness=bit_harness(variant)) as (exe,identity):
                if any(identity[k]!=old["identity"][k] for k in ("source_sha256","generated_cpp_sha256","generated_header_sha256","compiler")):
                    raise ValueError("Frozen upstream compiled source changed.")
                metrics={};raw={}
                for kind,x in xs.items():
                    a,d,e,b=capture(exe,x);raw[kind]=(a,d,e,b);original=old["stimuli"][kind]
                    if direct.trace_hash(a)!=original["native_sha256"] or direct.trace_hash(d)!=original["pre_output_sha256"]:
                        raise ValueError("Frozen decimal scalar or pre-output hash changed.")
                    require_replay(variant,d,b)
                    historical=output.candidate_metrics(a,js[kind],kind,case,obs,prior,refs,f)
                    if any(original.get(k)!=v for k,v in historical.items()):
                        raise ValueError("Historical decimal metrics changed.")
                    measured=output.candidate_metrics(e,js[kind],kind,case,obs,prior,refs,f)
                    metrics[kind]={"historical":historical,"exact":measured,
                        "decimal_sha256":direct.trace_hash(a),"pre_output_sha256":direct.trace_hash(d),
                        "exact_sha256":direct.trace_hash(e),"bits_le_sha256":bits_hash(b),
                        "negative_bit_control":corrupted_bits_control(variant,a,d,b)}
                    if kind=="impulse":metrics[kind]["residuals"]=residual_metrics(a,d,e,theory,f)
                x=xs["nonimpulse"];blocks=direct.partition(len(x));a,d,e,b=raw["nonimpulse"]
                part=capture(exe,x,blocks);fresh=capture(exe,x);negative=capture(exe,x,blocks,True)
                state={"partition_equal":all(np.array_equal(v,w) for v,w in zip(raw["nonimpulse"],part,strict=True)),
                       "fresh_equal":all(np.array_equal(v,w) for v,w in zip(raw["nonimpulse"],fresh,strict=True)),
                       "negative_difference":poly.peak(a,negative[0])}
                state["qualified"]=bool(state["partition_equal"] and state["fresh_equal"] and state["negative_difference"]>1e-6)
                if state!=old["state"]:raise ValueError("Historical state controls changed.")
                state["exact_negative_difference"]=poly.peak(e,negative[2])
                state["exact_qualified"]=bool(state["partition_equal"] and state["fresh_equal"] and state["exact_negative_difference"]>1e-6)
            def qualified(label,prefix,passed):
                return bool(all(m[label][prefix+"_waveform_ok"] for m in metrics.values())
                    and metrics["impulse"][label][prefix+"_frequency_ok"]
                    and metrics["impulse"][label]["nominal_ok"] and passed)
            historical_gate=qualified("historical","diagnostic",state["qualified"])
            historical_original=qualified("historical","original",state["qualified"])
            if (historical_gate,historical_original)!=(old["diagnostic_qualified"],old["original_qualified"]):
                raise ValueError("Historical qualification changed.")
            row.update(status="measured",stimuli=metrics,state=state,identity=identity,
                       historical_qualified=historical_gate,historical_original_qualified=historical_original,
                       exact_qualified=qualified("exact","diagnostic",state["exact_qualified"]),
                       exact_original_qualified=qualified("exact","original",state["exact_qualified"]))
        except (ValueError,RuntimeError,OSError,subprocess.SubprocessError,np.linalg.LinAlgError) as exc:
            row.update(status="blocked",reason=str(exc),exact_qualified=False)
        result.append(row)
    return result


def run(old,tail,attribution_path,output_path):
    previous=exact_history(old,tail,attribution_path,output_path)
    cases={c.name:c for c in holdout.population()};rows=[]
    for name,obs,_,passed in attribution.SPOTS:
        row={"network":name,"output":obs,"prior_frequency_gate":passed}
        try:result=measure(cases[name],obs,*previous[name,obs])
        except (ValueError,RuntimeError,OSError,subprocess.SubprocessError,np.linalg.LinAlgError) as exc:
            result=[{"variant":v,"status":"blocked","reason":str(exc),"exact_qualified":False} for v in output.NTF]
        row.update(variants=result,status="measured" if all(r["status"]=="measured" for r in result) else "incomplete")
        rows.append(row)
    summary={}
    for v in output.NTF:
        pairs=[(row,next(x for x in row["variants"] if x["variant"]==v)) for row in rows]
        summary[v]={label:{"targets":sum(m.get(label,False) for row,m in pairs if not row["prior_frequency_gate"]),
                            "controls":sum(m.get(label,False) for row,m in pairs if row["prior_frequency_gate"])}
                   for label in ("historical_qualified","exact_qualified")}
    return {"scope":"actual scalar-bit transport diagnostic; historical dispositions retained",
            "prior_sha256":OUTPUT_SHA,"status":"measured" if all(r["status"]=="measured" for r in rows) else "incomplete",
            "rows":rows,"summary":summary}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ("old","tail","spectral","output"):p.add_argument("--"+arg,type=Path,required=True)
    a=p.parse_args();report=run(a.old,a.tail,a.spectral,a.output)
    print(json.dumps(report,indent=2,allow_nan=False))
    raise SystemExit(0 if report["status"]=="measured" else 1)
