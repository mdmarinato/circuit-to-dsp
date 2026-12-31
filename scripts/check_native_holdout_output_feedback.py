"""Fixed final-output residual filters on the frozen seven-case cohort."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess

import numpy as np

from scripts import check_native_adaptive_holdout as holdout
from scripts import check_native_holdout_spectral_attribution as attribution
from scripts import check_native_polyphase_host as native
from scripts import check_native_quantization_feedback as feedback
from scripts import check_native_physical_state_precision as physical
from scripts import check_nominal_rate_fidelity as rates
from scripts import check_oversampled_host_fidelity as direct
from scripts import check_polyphase_host_fidelity as poly

SPECTRAL_SHA="a228dc54f43f6fd7267b4957e5f344f57880f7e195f63886eb5d1d47bb658295"
NOTCH_COS=math.cos(2*math.pi*21000/48000)
NTF={
    "baseline":(-1.,),
    "dc2":(-2.,1.),
    "nyq1":(1.,),
    "nyq2":(2.,1.),
    "ends1":(0.,-1.),
    "ends2":(0.,-2.,0.,1.),
    "dc_high":(-1.-2.*NOTCH_COS,1.+2.*NOTCH_COS,-1.),
    "dc2_high":(-2.-2.*NOTCH_COS,2.+4.*NOTCH_COS,-2.-2.*NOTCH_COS,1.),
}


def prior_map(old_path,tail_path,spectral_path):
    base=attribution.prior_map(old_path,tail_path)
    old=attribution.exact_report(old_path,attribution.OLD_SHA)
    report=attribution.exact_report(spectral_path,SPECTRAL_SHA)
    if report["status"]!="measured" or len(report["rows"])!=len(attribution.SPOTS):
        raise ValueError("Incomplete spectral attribution.")
    rows={(r["network"],r["output"]):r for r in report["rows"]}
    networks={n["network"]:n for n in old["networks"]}
    result={}
    for name,out,_,_ in attribution.SPOTS:
        prior=base[name,out];layers=rows[name,out]
        if layers["status"]!="measured" or layers["previous"]!=prior:
            raise ValueError("Frozen spectral observation mismatch.")
        previous=next(o for o in networks[name]["outputs"] if o["output"]==out)
        r=previous["original"]["result"]
        alternative=next(s for s in previous["alternative"] if s["stimulus"]=="nonimpulse")
        result[name,out]={"prior":prior,"D_hash":layers["hashes"]["D"],
                         "impulse":{"C":prior["hashes"]["J"],"N":prior["hashes"]["A"],"S":prior["hashes"]["S"]},
                         "nonimpulse":{"C":r["nonimpulse"]["js_sha256"],"N":r["nonimpulse"]["native_sha256"],
                                       "S":alternative["S_sha256"],"J":r["nonimpulse"]["original_js_sha256"]}}
    extended=attribution.exact_report(tail_path,attribution.TAIL_SHA)
    for name,out,kind,_ in attribution.SPOTS:
        if kind=="old":
            r=next(o for o in networks[name]["outputs"] if o["output"]==out)["original"]["result"]
            result[name,out]["impulse"]["J"]=r["impulse"]["original_js_sha256"]
        else:
            deck=next(n for n in extended["decks"] if n["network"]==name)
            r=next(o for o in deck["outputs"] if o["output"]==out)
            result[name,out]["impulse"]["J"]=r["raw_hashes"]["J"]
    return result


def output_harness(mode,factor=8):
    if mode not in NTF:raise ValueError("Unknown frozen output filter.")
    if factor not in (4,8):raise ValueError("Frozen output-filter factor required.")
    base=feedback.host_harness(factor,"all")
    if base.count("int main(int argc,char**argv){")!=1:raise ValueError("Unexpected native entry boundary.")
    body=base.split("int main(int argc,char**argv){")[0]
    body=feedback.replace_once(body,"float process(float x, bool wire) {","float process(float x, bool wire, double& preout) {")
    body=feedback.replace_once(body,"    const double adjusted_output=out+output_residual;",
                               "    preout=out;\n    const double adjusted_output=out+output_residual;")
    if mode!="baseline":
        coeff=NTF[mode];count=len(coeff)
        body=feedback.replace_once(body,"  double output_residual=0.;",f"  std::array<double,{count}> output_errors{{}};")
        original="""    const double adjusted_output=out+output_residual;
    const float scalar_output=static_cast<float>(adjusted_output);
    output_residual=adjusted_output-static_cast<double>(scalar_output);"""
        lines=["    double adjusted_output=out;"]
        lines += [f"    adjusted_output -= ({value:.17g}) * output_errors[{i}];" for i,value in enumerate(coeff) if value!=0.]
        lines += ["    const float scalar_output=static_cast<float>(adjusted_output);"]
        lines += [f"    output_errors[{i}]=output_errors[{i-1}];" for i in range(count-1,0,-1)]
        lines += ["    output_errors[0]=adjusted_output-static_cast<double>(scalar_output);"]
        body=feedback.replace_once(body,original,"\n".join(lines))
    return body+"""int main(){
  Host host{};
  char token[128];
  while(std::scanf("%127s",token)==1){
    if(std::strcmp(token,"|")==0)continue;
    if(std::strcmp(token,"!")==0){host=Host{};continue;}
    char* end=nullptr;
    float x=std::strtof(token,&end);
    if(end==token || *end || !std::isfinite(x))return 3;
    double preout=0.;
    float y=host.process(x,false,preout);
    if(!std::isfinite(y)||!std::isfinite(preout))return 4;
    std::printf("%.10g %.17g\\n",y,preout);
  }
  return 0;
}
"""


def native_capture(exe,x,blocks=None,reset=False):
    x=poly.finite_vector(x)
    if len(x)>32768:raise ValueError("Frozen output filter capture too long.")
    sizes=direct.checked_blocks(len(x),blocks);tokens=[];offset=0
    for length in sizes:
        tokens.append("!" if reset else "|")
        tokens.extend(format(v,".17g") for v in x[offset:offset+length]);offset+=length
    raw=subprocess.check_output([str(exe)],input="\n".join(tokens)+"\n",text=True,timeout=60)
    rows=np.asarray([[float(v) for v in line.split()] for line in raw.splitlines()],dtype=float)
    if rows.shape!=(len(x),2) or not np.isfinite(rows).all():raise ValueError("Invalid native output capture.")
    return rows[:,0],rows[:,1]


def replay(mode,values):
    coeff=NTF[mode];history=[0.]*len(coeff);output=np.empty(len(values),dtype=np.float32)
    for i,value in enumerate(values):
        adjusted=float(value)
        if mode=="baseline":
            adjusted+=history[0]
        else:
            for j,a in enumerate(coeff):
                if a!=0.:adjusted-=a*history[j]
        rounded=np.float32(adjusted)
        if not np.isfinite(rounded):raise ValueError("Nonfinite replay scalar.")
        output[i]=rounded;history=[adjusted-float(rounded),*history[:-1]]
    return output


def candidate_metrics(y,js,kind,case,out,prior,refs,f):
    error={"native_vs_candidate":poly.peak(y,js["C"]),"native_vs_stable":poly.peak(y,js["S"]),
           "native_vs_original":poly.peak(y,js["J"]),"candidate_vs_stable":poly.peak(js["C"],js["S"]),
           "candidate_vs_original":poly.peak(js["C"],js["J"])}
    row={"waveform_errors":error,
         "diagnostic_waveform_ok":bool(max(error["native_vs_candidate"],error["native_vs_stable"])<=native.NATIVE_WAVEFORM_V and error["candidate_vs_stable"]<=physical.JS_REFERENCE_LIMIT),
         "original_waveform_ok":bool(max(error["native_vs_candidate"],error["native_vs_original"])<=native.NATIVE_WAVEFORM_V and error["candidate_vs_original"]<=physical.JS_REFERENCE_LIMIT)}
    if kind=="impulse":
        factor=prior["rate"]//48000;theory=direct.multirate_theory(case,out,f,factor,prior["mode"])
        responses={k:direct.dtft(v,f,48000) for k,v in {"native":y,**js}.items()}
        metrics={k:rates.errors(v,theory) for k,v in responses.items()}
        tails={k:float(np.max(abs(v[-256:]))) for k,v in {"native":y,**js}.items()}
        nominal=rates.nominal_metrics(f,responses["native"]*direct.alignment(f,factor),refs[out])
        def gate(names):return all(rates.within_implementation_limits(metrics[name]) and tails[name]<=direct.TAIL_LIMIT for name in names)
        row.update(frequency_errors=metrics,tails=tails,nominal_metrics=nominal,
                   native_frequency_ok=gate(("native",)),diagnostic_frequency_ok=gate(("native","C","S")),
                   original_frequency_ok=gate(("native","C","J")),nominal_ok=bool(nominal["max_gain_db"]<=rates.BAND_LIMIT[0] and nominal["max_phase_deg"]<=rates.BAND_LIMIT[1]))
    return row


def measure(case,out,previous):
    prior=previous["prior"];rate=prior["rate"];mode=prior["mode"];factor=rate//48000
    impulse=np.zeros(prior["samples"]);impulse[0]=1.
    xs={"impulse":impulse,"nonimpulse":direct.series_nonimpulse_stimulus()}
    source=feedback.shaped_source(case,out,rate,mode,"all")
    sources={"C":source,"J":rates.diagnostic_source(case,out,rate,mode),"S":holdout.reference_source(case,out,rate,mode)}
    js={}
    for kind,x in xs.items():
        js[kind]={}
        for label,src in sources.items():
            trace,compiler=native.js_render(src,x,factor)
            if direct.trace_hash(trace)!=previous[kind][label] or (label=="C" and compiler!=prior["compiler"]):
                raise ValueError("Frozen compiled reference trace changed.")
            js[kind][label]=trace
    f,refs,ratios=direct.nominal_reference(case)
    if ratios[out]>1:raise ValueError("Nominal reference refused.")
    baseline_D={};rows=[]
    for variant in NTF:
        row={"variant":variant,"coefficients":list(NTF[variant])}
        try:
            with native.native_executable(source,rate,harness=output_harness(variant)) as (exe,identity):
                if any(identity[k]!=prior["identity"][k] for k in ("source_sha256","generated_cpp_sha256","generated_header_sha256","compiler")):
                    raise ValueError("Frozen upstream compiled source changed.")
                raw={};metrics={}
                for kind,x in xs.items():
                    y,d=native_capture(exe,x);raw[kind]=(y,d)
                    oh=direct.trace_hash(y);dh=direct.trace_hash(d)
                    if variant=="baseline":
                        if oh!=previous[kind]["N"] or (kind=="impulse" and dh!=previous["D_hash"]):
                            raise ValueError("Frozen baseline output or pre-output sum changed.")
                        baseline_D[kind]=dh
                    if kind not in baseline_D or dh!=baseline_D[kind]:
                        raise ValueError("Upstream pre-output sum differs from baseline.")
                    exact=replay(variant,d).tobytes()==y.astype(np.float32).tobytes()
                    if not exact:raise ValueError("Output rounding replay differs.")
                    metrics[kind]={**candidate_metrics(y,js[kind],kind,case,out,prior,refs,f),
                                   "native_sha256":oh,"pre_output_sha256":dh,"rounding_exact":exact}
                x=xs["nonimpulse"];y=raw["nonimpulse"][0]
                blocks=direct.partition(len(x))
                blocked,bd=native_capture(exe,x,blocks)
                fresh,fd=native_capture(exe,x)
                negative,_=native_capture(exe,x,blocks,True)
                state={"partition_equal":bool(np.array_equal(y,blocked) and np.array_equal(raw["nonimpulse"][1],bd)),
                       "fresh_equal":bool(np.array_equal(y,fresh) and np.array_equal(raw["nonimpulse"][1],fd)),
                       "negative_difference":poly.peak(y,negative)}
                state["qualified"]=bool(state["partition_equal"] and state["fresh_equal"] and state["negative_difference"]>1e-6)
            impulse_metrics=metrics["impulse"]
            diag=bool(all(m["diagnostic_waveform_ok"] for m in metrics.values()) and impulse_metrics["diagnostic_frequency_ok"] and impulse_metrics["nominal_ok"] and state["qualified"])
            original=bool(all(m["original_waveform_ok"] for m in metrics.values()) and impulse_metrics["original_frequency_ok"] and impulse_metrics["nominal_ok"] and state["qualified"])
            row.update(status="measured",identity=identity,stimuli=metrics,state=state,diagnostic_qualified=diag,original_qualified=original)
        except (ValueError,RuntimeError,OSError,subprocess.SubprocessError,np.linalg.LinAlgError) as exc:
            row.update(status="blocked",reason=str(exc),diagnostic_qualified=False,original_qualified=False)
        rows.append(row)
    return {"status":"measured" if all(r["status"]=="measured" for r in rows) else "incomplete",
            "previous":prior,"variants":rows}


def run(old_path,tail_path,spectral_path):
    frozen=prior_map(old_path,tail_path,spectral_path);cases={r.name:r for r in holdout.population()}
    rows=[]
    for name,out,_,passed in attribution.SPOTS:
        row={"network":name,"output":out,"prior_frequency_gate":passed}
        try:row.update(measure(cases[name],out,frozen[name,out]))
        except (ValueError,RuntimeError,OSError,subprocess.SubprocessError,np.linalg.LinAlgError) as exc:
            row.update(status="blocked",reason=str(exc),variants=[{"variant":v,"status":"blocked","diagnostic_qualified":False} for v in NTF])
        rows.append(row)
    summary={}
    for v in NTF:
        stages=[(r,next(x for x in r["variants"] if x["variant"]==v)) for r in rows]
        recovery=sum(m["diagnostic_qualified"] for r,m in stages if not r["prior_frequency_gate"])
        controls=sum(m["diagnostic_qualified"] for r,m in stages if r["prior_frequency_gate"])
        summary[v]={"target_recovered":recovery,"controls_preserved":controls,"all_pass":recovery==3 and controls==4}
    return {"scope":"fixed output-quantizer diagnostics, original dispositions retained","prior_sha256":SPECTRAL_SHA,
            "status":"measured" if all(r["status"]=="measured" for r in rows) else "incomplete",
            "variants":list(NTF),"rows":rows,"summary":summary}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--old",required=True,type=Path);p.add_argument("--tail",required=True,type=Path);p.add_argument("--spectral",required=True,type=Path)
    a=p.parse_args();report=run(a.old,a.tail,a.spectral);print(json.dumps(report,indent=2,allow_nan=False))
    raise SystemExit(0 if report["status"]=="measured" else 1)
