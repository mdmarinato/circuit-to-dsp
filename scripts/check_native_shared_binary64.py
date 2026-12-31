"""Actual shared raw binary64 return and exact scalar identity."""
import argparse
import json
from pathlib import Path
import subprocess

import numpy as np

from scripts import check_native_binary64_output as scalar64
from scripts import check_native_bounded_amplitude_sweep as sweep
from scripts import check_native_second_holdout_shared as sustained
from scripts import check_native_guard_horizon_holdout as scalar
from scripts import check_native_shared_observations as shared
from scripts import check_native_shared_bits_plugin as numeric
from scripts import check_native_holdout_spectral_attribution as attribution
from scripts import check_native_holdout_bits as bits
from scripts import check_native_quantization_feedback as feedback
from scripts import check_native_adaptive_holdout as holdout
from scripts import check_native_polyphase_host as native
from scripts import check_nominal_rate_fidelity as rates
from scripts import check_oversampled_host_fidelity as direct
from scripts import check_polyphase_host_fidelity as poly

PRIOR_SHA="a6123e41c714f82be8a4ea3177f5c8d832a2465acf20189ab01baecaddf7f71a"


def shared64_harness(factor,count):
    body=shared.shared_harness(factor,count)
    if body.count("int main(){")!=1:raise ValueError("Unexpected shared host boundary.")
    body=body.split("int main(){",1)[0]
    body=feedback.replace_once(body,"#include <cstring>","#include <cstring>\n#include <cstdint>\n#include <limits>")
    body=feedback.replace_once(body,"  std::array<double,N> output_residual{};\n","")
    body=feedback.replace_once(body,"std::array<float,N> process(float x)","std::array<double,N> process(float x)")
    body=feedback.replace_once(body,"""    std::array<float,N> result{};
    for(int c=0;c<N;++c){
      const double adjusted_output=out[c]+output_residual[c];
      const float scalar_output=static_cast<float>(adjusted_output);
      output_residual[c]=adjusted_output-static_cast<double>(scalar_output);
      result[c]=scalar_output;
    }
    return result;""","    return out;")
    return body+"""int main(){
  static_assert(sizeof(double)==8 && std::numeric_limits<double>::is_iec559 &&
                std::numeric_limits<double>::digits==53, "Expected binary64");
  Host host{};
  char token[128];
  while(std::scanf("%127s",token)==1){
    if(std::strcmp(token,"|")==0)continue;
    if(std::strcmp(token,"!")==0){host=Host{};continue;}
    char* end=nullptr;
    float x=std::strtof(token,&end);
    if(end==token || *end || !std::isfinite(x))return 3;
    const auto y=host.process(x);
    for(const double value:y){
      if(!std::isfinite(value))return 4;
      uint64_t code=0;
      std::memcpy(&code,&value,sizeof(code));
      unsigned char raw[8];
      for(unsigned i=0;i<8;++i)raw[i]=static_cast<unsigned char>((code>>(8*i))&255u);
      if(std::fwrite(raw,1,8,stdout)!=8)return 5;
    }
  }
  std::fprintf(stderr,"calls %zu\\n",calls);
  return 0;
}
"""


def decode(raw,count,lanes):
    return scalar64.decode(raw,count*lanes).reshape(count,lanes).T.copy()


def capture(exe,x,factor,count,blocks=None,reset=False):
    x=poly.finite_vector(x)
    if len(x)>32768:raise ValueError("Shared binary64 capture too long.")
    tokens=[];offset=0
    for length in direct.checked_blocks(len(x),blocks):
        tokens.append("!" if reset else "|")
        tokens.extend(format(v,".17g") for v in x[offset:offset+length]);offset+=length
    p=subprocess.run([str(exe)],input=("\n".join(tokens)+"\n").encode(),capture_output=True,timeout=60)
    if p.returncode or p.stderr!=f"calls {len(x)*factor}\n".encode():
        raise ValueError("Shared binary64 call witness differs.")
    return decode(p.stdout,len(x),count)


def load_prior(plan,path):
    p=attribution.exact_report(plan,scalar.PLAN_SHA);r=attribution.exact_report(path,PRIOR_SHA)
    if p["status"]!="measured" or r["status"]!="measured" or r["sweep_sha256"]!=scalar64.SWEEP_SHA:
        raise ValueError("Frozen scalar binary64 comparison incomplete.")
    cases={c.name:c for c in scalar.planner.population()};plans={n["network"]:n for n in p["networks"]}
    rows=[]
    for n,name in zip(r["rows"],sweep.NAMES,strict=True):
        if n["network"]!=name or n["selection"]!=plans[name]["selection"] or n["status"]!="measured":
            raise ValueError("Frozen shared64 deck differs.")
        rows.append((cases[name],plans[name],n))
    return rows


def measure(case,plan,prior):
    rate,mode=plan["selection"];factor=rate//48000;count=len(case.outputs)
    inputs={**scalar.inputs_for(plan),**sweep.stimuli()}
    ref=direct.nominal_reference(case);f,refs,_=ref
    if scalar.planner.ref_hashes(ref)!=plan["reference"]:raise ValueError("Frozen nominal reference changed.")
    source=shared.shared_source(case,rate,mode);reference={};compiler=None
    for kind,x in inputs.items():
        c,ch=shared.shared_js_render(source,x,factor,count)
        if compiler and compiler!=ch:raise ValueError("Shared compiled JS identity changed.")
        compiler=ch;reference[kind]={}
        for i,o in enumerate(case.outputs):
            j,_=native.js_render(rates.diagnostic_source(case,o,rate,mode),x,factor)
            s,_=native.js_render(holdout.reference_source(case,o,rate,mode),x,factor)
            js={"C":c[i],"J":j,"S":s};p=prior["outputs"][i]["stimuli"][kind]
            if {k:direct.trace_hash(v) for k,v in js.items()}!=p["reference_sha256"]:
                raise ValueError("Frozen shared candidate or stable/original reference differs.")
            reference[kind][o]=js
    raw={};state={}
    with native.native_executable(source,rate,harness=shared64_harness(factor,count)) as (exe,identity):
        for kind,x in inputs.items():
            whole=capture(exe,x,factor,count);raw[kind]=whole
            part=capture(exe,x,factor,count,direct.partition(len(x)))
            fresh=capture(exe,x,factor,count);negative=capture(exe,x,factor,count,direct.partition(len(x)),True)
            state[kind]={"partition_equal":whole.tobytes()==part.tobytes(),"fresh_equal":whole.tobytes()==fresh.tobytes(),"negative":negative}
    outputs=[];traces={}
    for i,o in enumerate(case.outputs):
        old=prior["outputs"][i]
        if old["output"]!=o:raise ValueError("Frozen lane order changed.")
        st={};traces[o]={}
        for kind,x in inputs.items():
            p=old["stimuli"][kind];y=raw[kind][i]
            control=scalar64.bit_control(y,p["raw_le_sha256"])
            permuted=direct.trace_hash(raw[kind][(i+1)%count])!=p["raw_le_sha256"]
            s=state[kind];w={"partition_equal":s["partition_equal"],"fresh_equal":s["fresh_equal"],"negative_difference":poly.peak(y,s["negative"][i])}
            w["qualified"]=bool(w["partition_equal"] and w["fresh_equal"] and w["negative_difference"]>1e-6)
            js=reference[kind][o];m=numeric.numerical(y,js,kind,case,o,rate,mode,f,refs)
            prec=p["precision"]
            def gate(prefix):return bool(numeric.gate(m,prefix) and prec["precision_ok"] and prec.get("spectral_ok",True) and w["qualified"])
            if direct.trace_hash(y)!=p["frozen_D_sha256"] or not control["refused"] or not permuted or w!=p["state"] or m!=p["numeric"] or gate("diagnostic")!=p["qualified"] or gate("original")!=p["original_reference_qualified"]:
                raise ValueError("Frozen scalar raw bits/state/numeric disposition differs.")
            st[kind]={"raw_le_sha256":direct.trace_hash(y),"reference_sha256":p["reference_sha256"],
                "bit_negative":control,"permuted_refused":permuted,"state":w,"numeric_exact":True,
                "qualified":p["qualified"],"historical":p["historical"]}
            traces[o][kind]={**js,"N":y}
        prefix={}
        if "extended" in inputs:
            prefix={"raw_binary64":raw["impulse"][i].tobytes()==raw["extended"][i][:len(raw["impulse"][i])].tobytes(),
                    **{k:v.tobytes()==reference["extended"][o][k][:len(v)].tobytes() for k,v in reference["impulse"][o].items()}}
        if prefix!=old["prefix"]:raise ValueError("Frozen scalar raw prefix changed.")
        outputs.append({"output":o,"stimuli":st,"prefix":prefix,"short_qualified":old["short_qualified"],
                        "selected_qualified":old["selected_qualified"],"extended_qualified":old["extended_qualified"]})
    sums={k:sustained.sum_stimulus(traces,case.outputs,k,x,rate) for k,x in inputs.items()}
    pert={k:scalar.perturbed_control(case,traces,k,x,rate,mode) for k,x in inputs.items()}
    if sums!=prior["conservation"] or pert!=prior["perturbation"]:raise ValueError("Frozen scalar binary64 aggregate or negative differs.")
    calls={k:len(x)*factor for k,x in inputs.items()}
    return {"network":case.name,"status":"measured","selection":plan["selection"],"identity":identity,"js_compiler_sha256":compiler,
            "outputs":outputs,"conservation":sums,"perturbation":pert,"qualified":prior["qualified"],
            "short_qualified":prior["short_qualified"],"selected_qualified":prior["selected_qualified"],
            "calls":calls,"scalar_calls":{k:v*count for k,v in calls.items()},
            "structural_fir_multiplies_per_base_frame":{"scalar":2*count*len(direct.taps(factor)),"shared":(count+1)*len(direct.taps(factor))}}


def run(plan,prior):
    rows=[]
    for c,p,r in load_prior(plan,prior):
        try:row=measure(c,p,r)
        except (ValueError,RuntimeError,OSError,subprocess.SubprocessError,np.linalg.LinAlgError) as exc:
            row={"network":c.name,"status":"blocked","reason":str(exc),"outputs":[]}
        rows.append(row)
    return {"scope":"actual shared binary64 output; exact scalar dispositions retained","prior_sha256":PRIOR_SHA,
            "status":"measured" if all(x["status"]=="measured" for x in rows) else "incomplete","rows":rows}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--plan",required=True,type=Path);p.add_argument("--prior",required=True,type=Path)
    a=p.parse_args();r=run(a.plan,a.prior);print(json.dumps(r,indent=2,allow_nan=False));raise SystemExit(0 if r["status"]=="measured" else 1)
