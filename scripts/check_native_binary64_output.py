"""Actual native binary64 final-output diagnostic with frozen prior bit witnesses."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

import numpy as np

from scripts import check_native_bounded_amplitude_sweep as sweep
from scripts import check_native_bounded_wider as wider
from scripts import check_native_second_holdout_shared as sustained
from scripts import check_native_guard_horizon_holdout as scalar
from scripts import check_native_shared_bits_plugin as numeric
from scripts import check_native_holdout_spectral_attribution as attribution
from scripts import check_native_holdout_bits as bits
from scripts import check_native_bits_policy as policy
from scripts import check_native_adaptive_holdout as holdout
from scripts import check_native_quantization_feedback as feedback
from scripts import check_native_polyphase_host as native
from scripts import check_nominal_rate_fidelity as rates
from scripts import check_oversampled_host_fidelity as direct
from scripts import check_polyphase_host_fidelity as poly

SWEEP_SHA="f50faaa5c555fa6ddb31fd5e76d07b472927b7f57ac8c4796d44641ad51b913c"
STRATEGIES=wider.STRATEGIES


def binary64_harness(factor):
    body=bits.bit_harness("baseline",factor)
    if body.count("int main(){")!=1:raise ValueError("Unexpected native entry boundary.")
    body=body.split("int main(){",1)[0]
    body=feedback.replace_once(body,"#include <cstring>","#include <cstring>\n#include <limits>")
    body=feedback.replace_once(body,"  double output_residual=0.;\n","")
    body=feedback.replace_once(body,"float process(float x, bool wire, double& preout) {","double process(float x, bool wire) {")
    body=feedback.replace_once(body,"""    preout=out;
    const double adjusted_output=out+output_residual;
    const float scalar_output=static_cast<float>(adjusted_output);
    output_residual=adjusted_output-static_cast<double>(scalar_output);
    return scalar_output;""","    return out;")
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
    const double y=host.process(x,false);
    if(!std::isfinite(y))return 4;
    uint64_t code=0;
    std::memcpy(&code,&y,sizeof(code));
    unsigned char raw[8];
    for(unsigned i=0;i<8;++i)raw[i]=static_cast<unsigned char>((code>>(8*i))&255u);
    if(std::fwrite(raw,1,8,stdout)!=8)return 5;
  }
  return 0;
}
"""


def decode(raw,count):
    if len(raw)!=8*count:raise ValueError("Binary64 capture size differs.")
    values=np.frombuffer(raw,dtype="<f8").copy()
    if not np.isfinite(values).all():raise ValueError("Nonfinite binary64 sample.")
    return values


def capture(exe,x,blocks=None,reset=False):
    x=poly.finite_vector(x)
    if len(x)>32768:raise ValueError("Binary64 capture too long.")
    tokens=[];offset=0
    for size in direct.checked_blocks(len(x),blocks):
        tokens.append("!" if reset else "|")
        tokens.extend(format(v,".17g") for v in x[offset:offset+size]);offset+=size
    raw=subprocess.check_output([str(exe)],input=("\n".join(tokens)+"\n").encode(),timeout=60)
    return decode(raw,len(x))


def bit_control(x,expected):
    raw=np.asarray(x,dtype="<f8").tobytes()
    actual=sha256(raw).hexdigest()
    if actual!=expected:raise ValueError("Frozen binary64 pre-output bits differ.")
    i=int(np.argmax(abs(x)));bad=bytearray(raw);bad[8*i]^=1
    return {"index":i,"code":f"{int(x[i:i+1].view('<u8')[0]):016x}",
            "mutant_sha256":sha256(bad).hexdigest(),"refused":sha256(bad).hexdigest()!=expected}


def load_prior(plan,scalar_path,wider_path,sweep_path):
    p=attribution.exact_report(plan,scalar.PLAN_SHA)
    s=attribution.exact_report(scalar_path,sustained.SCALAR_SHA)
    w=attribution.exact_report(wider_path,sweep.WIDER_SHA)
    a=attribution.exact_report(sweep_path,SWEEP_SHA)
    if any(r["status"]!="measured" for r in (p,s,w,a)):
        raise ValueError("Frozen binary64 comparison population incomplete.")
    maps=[{r["network"]:r for r in a["rows"]},{r["network"]:r for r in p["networks"]},
          {r["network"]:r for r in s["rows"]},{r["network"]:r for r in w["rows"]}]
    cases={c.name:c for c in scalar.planner.population()}
    rows=[]
    if set(maps[0])!=set(sweep.NAMES):raise ValueError("Frozen amplitude cohort differs.")
    for name in sweep.NAMES:
        case=cases[name];a_row,p_row,s_row,w_row=(m[name] for m in maps)
        if not (a_row["selection"]==p_row["selection"]==s_row["selection"]==w_row["selection"]):
            raise ValueError("Frozen rate/mapping changed.")
        rows.append((case,p_row,s_row,w_row,a_row))
    return rows


def prior_input(old,wrow,arow,o,kind):
    peak=kind in sweep.stimuli()
    source=arow if peak else wrow
    lane=next(x for x in source["outputs"] if x["output"]==o)
    prev={s:lane["variants"][s]["stimuli"][kind] for s in STRATEGIES}
    hashes={s:r["witnesses"]["pre_output_sha256"] for s,r in prev.items()}
    if len(set(hashes.values()))!=1:raise ValueError("Prior pre-output witnesses disagree.")
    if peak:
        refs=prev["unbounded"]["reference_hashes"]
    else:
        old_lane=next(x for x in old["outputs"] if x["output"]==o);refs=old_lane["reference_hashes"][kind]
    return {"D_sha256":hashes["unbounded"],"reference_sha256":refs,
            "precision":prev["unbounded"]["precision"],"historical":{s:r["qualified"] for s,r in prev.items()},
            "identity":lane["variants"]["unbounded"]["identity"]}


def measure_lane(case,o,plan,old,wrow,arow,inputs,reference):
    rate,mode=plan["selection"];factor=rate//48000;f,refs,_=reference
    src=feedback.shaped_source(case,o,rate,mode,"all")
    all_refs={};expected={}
    for kind,x in inputs.items():
        expected[kind]=prior_input(old,wrow,arow,o,kind);js={}
        for name,source in (("C",src),("S",holdout.reference_source(case,o,rate,mode)),("J",rates.diagnostic_source(case,o,rate,mode))):
            js[name],_=native.js_render(source,x,factor)
        if {k:direct.trace_hash(v) for k,v in js.items()}!=expected[kind]["reference_sha256"]:
            raise ValueError("Frozen independent JS reference differs.")
        all_refs[kind]=js
    records={};raw={};traces={}
    with native.native_executable(src,rate,harness=binary64_harness(factor)) as (exe,identity):
        for kind,x in inputs.items():
            p=expected[kind];old_id=p["identity"]
            if any(identity[k]!=old_id[k] for k in ("source_sha256","generated_cpp_sha256","generated_header_sha256","compiler")):
                raise ValueError("Binary64 transport changed upstream identity.")
            y=capture(exe,x);raw[kind]=y
            control=bit_control(y,p["D_sha256"])
            if not control["refused"]:raise ValueError("Binary64 mutation escaped detection.")
            blocks=direct.partition(len(x));part=capture(exe,x,blocks);fresh=capture(exe,x);reset=capture(exe,x,blocks,True)
            state={"partition_equal":y.tobytes()==part.tobytes(),"fresh_equal":y.tobytes()==fresh.tobytes(),
                   "negative_difference":poly.peak(y,reset)}
            state["qualified"]=bool(state["partition_equal"] and state["fresh_equal"] and state["negative_difference"]>1e-6)
            js=all_refs[kind];m=numeric.numerical(y,js,kind,case,o,rate,mode,f,refs);prec=p["precision"]
            def gate(prefix):return bool(numeric.gate(m,prefix) and prec["precision_ok"] and prec.get("spectral_ok",True) and state["qualified"])
            records[kind]={"raw_le_sha256":direct.trace_hash(y),"frozen_D_sha256":p["D_sha256"],
                "reference_sha256":p["reference_sha256"],"precision":prec,"state":state,"bit_negative":control,
                "numeric":m,"historical":p["historical"],"qualified":gate("diagnostic"),
                "original_reference_qualified":gate("original")}
            traces[kind]={**js,"N":y}
    prefix={}
    if "extended" in inputs:
        prefix={"raw_binary64":raw["impulse"].tobytes()==raw["extended"][:len(raw["impulse"])].tobytes(),
                **{k:v.tobytes()==all_refs["extended"][k][:len(v)].tobytes() for k,v in all_refs["impulse"].items()}}
    if not all(prefix.values()):raise ValueError("Longer raw binary64 prefix changed.")
    chosen="extended" if "extended" in inputs else "impulse"
    return {"output":o,"status":"measured","identity":identity,"stimuli":records,"prefix":prefix,
            "short_qualified":all(records[k]["qualified"] for k in ("impulse","nonimpulse")),
            "selected_qualified":all(records[k]["qualified"] for k in (chosen,"nonimpulse")),
            "extended_qualified":records["extended"]["qualified"] if prefix else None},traces


def measure_deck(case,plan,old,wrow,arow):
    rate,mode=plan["selection"];inputs={**scalar.inputs_for(plan),**sweep.stimuli()}
    reference=direct.nominal_reference(case)
    if scalar.planner.ref_hashes(reference)!=plan["reference"]:raise ValueError("Frozen nominal reference differs.")
    outputs=[];traces={}
    for o in case.outputs:
        try:row,t=measure_lane(case,o,plan,old,wrow,arow,inputs,reference);traces[o]=t
        except (ValueError,RuntimeError,OSError,subprocess.SubprocessError,np.linalg.LinAlgError) as exc:
            row={"output":o,"status":"blocked","reason":str(exc)}
        outputs.append(row)
    if set(traces)!=set(case.outputs):return {"network":case.name,"status":"incomplete","selection":plan["selection"],"outputs":outputs}
    sums={k:sustained.sum_stimulus(traces,case.outputs,k,x,rate) for k,x in inputs.items()}
    pert={k:scalar.perturbed_control(case,traces,k,x,rate,mode) for k,x in inputs.items()}
    chosen="extended" if "extended" in inputs else "impulse"
    def agg(k):return sums[k]["qualified"] and pert[k]["negative_refused"]
    return {"network":case.name,"status":"measured","selection":plan["selection"],"outputs":outputs,
        "conservation":sums,"perturbation":pert,
        "qualified":{k:all(o["stimuli"][k]["qualified"] for o in outputs) and agg(k) for k in inputs},
        "short_qualified":all(o["short_qualified"] for o in outputs) and all(agg(k) for k in ("impulse","nonimpulse")),
        "selected_qualified":all(o["selected_qualified"] for o in outputs) and all(agg(k) for k in (chosen,"nonimpulse")),
        "historical_selected":{s:wrow["strategies"][s]["selected_qualified"] for s in STRATEGIES},
        "historical_short":{s:wrow["strategies"][s]["short_qualified"] for s in STRATEGIES},
        "historical_sustained":{s:arow["strategies"][s]["qualified"] for s in STRATEGIES}}


def run(plan,scalar_path,wider_path,sweep_path):
    rows=[]
    for c,p,s,w,a in load_prior(plan,scalar_path,wider_path,sweep_path):
        try:r=measure_deck(c,p,s,w,a)
        except (ValueError,RuntimeError,OSError,subprocess.SubprocessError,np.linalg.LinAlgError) as exc:
            r={"network":c.name,"status":"blocked","reason":str(exc),"outputs":[]}
        rows.append(r)
    observed=[n for n in rows if n["status"]=="measured"];lanes=[o for n in observed for o in n["outputs"]]
    summary={"short_lanes":sum(o["short_qualified"] for o in lanes),"selected_lanes":sum(o["selected_qualified"] for o in lanes),
             "extended_lanes":sum(o["extended_qualified"] is True for o in lanes),
             "short_decks":sum(n["short_qualified"] for n in observed),"selected_decks":sum(n["selected_qualified"] for n in observed),
             "sustained":{k:{"lanes":sum(o["stimuli"][k]["qualified"] for o in lanes),
                              "decks":sum(n["qualified"][k] for n in observed),
                              "original_reference":sum(o["stimuli"][k]["original_reference_qualified"] for o in lanes)} for k in sweep.stimuli()}}
    return {"scope":"actual binary64 standalone output; historical binary32 gates retained","sweep_sha256":SWEEP_SHA,
            "status":"measured" if all(n["status"]=="measured" for n in rows) else "incomplete","rows":rows,"summary":summary}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for a in ("plan","scalar","wider","sweep"):p.add_argument("--"+a,type=Path,required=True)
    a=p.parse_args();r=run(a.plan,a.scalar,a.wider,a.sweep);print(json.dumps(r,indent=2,allow_nan=False));raise SystemExit(0 if r["status"]=="measured" else 1)
