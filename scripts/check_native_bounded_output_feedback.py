"""Actual causal bounded output-feedback comparison on frozen peak refusals."""
import argparse
import json
from pathlib import Path
import subprocess

import numpy as np

from scripts import check_native_sustained_peak_attribution as peak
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

ATTRIBUTION_SHA="967269b832dce903ec6e610e01050f6d188adcc05dc55e9a195e0caa9ecbd166"
CAPS=(7e-8,7.5e-8,8e-8)
DEBTS=("carry","reset")
VARIANTS={f"{b*1e9:g}n_{debt}":(b,debt) for b in CAPS for debt in DEBTS}
IMPULSE_SPOTS=(
    ("holdout2_rlc_high_narrow:0","C","impulse",True),
    ("holdout2_rlc_high_narrow:0","R","impulse",True),
    ("holdout2_rlc_high_narrow:0","L","impulse",True),
    ("holdout2_rlc_high_moderate:0","C","impulse",True),
    ("holdout2_rlc_high_moderate:0","L","impulse",True),
    ("holdout2_rlc_low_broad:0","C","impulse",True),
    ("holdout2_rlc_low_moderate:0","C","extended",True),
)
SPOTS=peak.SPOTS+IMPULSE_SPOTS


def bounded_harness(mode,factor,cap,debt):
    if mode not in ("baseline","nyq1") or (cap,debt) not in VARIANTS.values():
        raise ValueError("Unknown frozen bounded feedback variant.")
    body=bits.bit_harness(mode,factor)
    body=feedback.replace_once(body,"#include <array>","#include <array>\n#include <algorithm>")
    body=feedback.replace_once(body,"double& preout) {","double& preout, double& debtout, int& corrected, int& saturated, int& impossible) {")
    state="output_residual" if mode=="baseline" else "output_errors[0]"
    old="    const float scalar_output=static_cast<float>(adjusted_output);\n    "+state+"=adjusted_output-static_cast<double>(scalar_output);"
    replace=f"""    const double cap={cap:.17g};
    const double debt_bound={4*cap:.17g};
    const float proposal=static_cast<float>(adjusted_output);
    const float nearest=static_cast<float>(out);
    float scalar_output=proposal;
    impossible=std::abs(static_cast<double>(nearest)-out)>cap;
    if(impossible) scalar_output=nearest;
    else if(std::abs(static_cast<double>(proposal)-out)>cap){{
      const double limited=std::clamp(adjusted_output,out-cap,out+cap);
      scalar_output=static_cast<float>(limited);
      if(std::abs(static_cast<double>(scalar_output)-out)>cap)
        scalar_output=std::nextafter(scalar_output,nearest);
      if(std::abs(static_cast<double>(scalar_output)-out)>cap) scalar_output=nearest;
    }}
    corrected=scalar_output!=proposal;
    double next_debt=adjusted_output-static_cast<double>(scalar_output);
    {"if(corrected||impossible) next_debt=0.;" if debt=="reset" else ""}
    saturated=std::abs(next_debt)>debt_bound;
    {state}=std::clamp(next_debt,-debt_bound,debt_bound);
    debtout={state};"""
    body=feedback.replace_once(body,old,replace)
    body=feedback.replace_once(body,"    float y=host.process(x,false,preout);",
        "    double debtout=0.;\n    int corrected=0,saturated=0,impossible=0;\n    float y=host.process(x,false,preout,debtout,corrected,saturated,impossible);")
    body=feedback.replace_once(body,'    std::printf("%.10g %.17g %08" PRIx32 "\\n",y,preout,bits);',
        '    std::printf("%.10g %.17g %08" PRIx32 " %.17g %d %d %d\\n",y,preout,bits,debtout,corrected,saturated,impossible);')
    return body


def decode(raw,count):
    rows=raw.splitlines()
    if len(rows)!=count:raise ValueError("Bounded capture population changed.")
    fields=[r.split() for r in rows]
    if any(len(v)!=7 or any(f not in ("0","1") for f in v[4:]) for v in fields):
        raise ValueError("Malformed bounded state witness.")
    a,d,e,b=bits.decode_capture("\n".join(" ".join(v[:3]) for v in fields),count)
    debt=np.asarray([float(v[3]) for v in fields],dtype=float)
    flags=np.asarray([[int(f) for f in v[4:]] for v in fields],dtype=np.int8)
    if not np.isfinite(debt).all():raise ValueError("Nonfinite output debt.")
    return a,d,e,b,debt,flags


def capture(exe,x,blocks=None,reset=False):
    x=poly.finite_vector(x)
    if len(x)>32768:raise ValueError("Bounded capture too long.")
    tokens=[];offset=0
    for size in direct.checked_blocks(len(x),blocks):
        tokens.append("!" if reset else "|")
        tokens.extend(format(v,".17g") for v in x[offset:offset+size]);offset+=size
    raw=subprocess.check_output([str(exe)],input="\n".join(tokens)+"\n",text=True,timeout=60)
    return decode(raw,len(x))


def replay(d,mode,cap,debt):
    if mode not in ("baseline","nyq1") or (cap,debt) not in VARIANTS.values():
        raise ValueError("Unexpected replay policy.")
    r=0.;values=[];states=[];flags=[]
    for x in d:
        x=float(x);a=x+r if mode=="baseline" else x-r
        p=np.float32(a);q=np.float32(x)
        impossible=abs(float(q)-x)>cap
        y=p
        if impossible:y=q
        elif abs(float(p)-x)>cap:
            y=np.float32(max(x-cap,min(x+cap,a)))
            if abs(float(y)-x)>cap:y=np.nextafter(y,q)
            if abs(float(y)-x)>cap:y=q
        corrected=bool(y!=p)
        n=a-float(y)
        if debt=="reset" and (corrected or impossible):n=0.
        saturated=abs(n)>4*cap
        r=max(-4*cap,min(4*cap,n))
        values.append(y);states.append(r);flags.append((corrected,saturated,impossible))
    return np.asarray(values,dtype=np.float32).view(np.uint32),np.asarray(states,dtype=float),np.asarray(flags,dtype=np.int8)


def replay_matches(raw,mode,cap,debt):
    _,d,_,b,r,f=raw
    expected,states,flags=replay(d,mode,cap,debt)
    return expected.tobytes()==b.tobytes() and states.tobytes()==r.tobytes() and flags.tobytes()==f.tobytes()


def control(raw,mode,cap,debt):
    a,d,e,b,r,f=raw;i=int(np.argmax(abs(e)));wrong=b.copy();wrong[i]^=np.uint32(1)
    bad=(a,d,e,wrong,r,f)
    return {"index":i,"decimal_refused":not np.array_equal(a.astype(np.float32).view(np.uint32),wrong),
            "replay_refused":not replay_matches(bad,mode,cap,debt)}


def load_prior(plan_path,scalar_path,sustained_path,attribution_path):
    p=attribution.exact_report(plan_path,scalar.PLAN_SHA);s=attribution.exact_report(scalar_path,sustained.SCALAR_SHA)
    u=attribution.exact_report(sustained_path,peak.PRIOR_SHA);a=attribution.exact_report(attribution_path,ATTRIBUTION_SHA)
    if any(r["status"]!="measured" for r in (p,s,u,a)):raise ValueError("Frozen report incomplete.")
    plans={r["network"]:r for r in p["networks"]};cases={c.name:c for c in scalar.planner.population()}
    originals={r["network"]:r for r in s["rows"]};shared={r["network"]:r for r in u["rows"]}
    att={(r["network"],r["output"],r["stimulus"]):r for r in a["rows"]}
    rows=[]
    for name,o,kind,passed in SPOTS:
        case=cases[name];plan=plans[name];rate,mode=plan["selection"]
        old=next(r for r in originals[name]["outputs"] if r["output"]==o)
        variant=policy.choice(o,"policy")
        if kind.startswith("multitone"):
            pr=next(r for r in shared[name]["strategies"]["policy"]["outputs"] if r["output"]==o)["stimuli"][kind]
            at=next(r for r in att[name,o,kind]["variants"] if r["variant"]==variant)
            if at["witnesses"]!=pr["witnesses"] or at["actual_qualified"]!=passed or pr["qualified"]!=passed:
                raise ValueError("Frozen sustained attribution differs.")
            prior={"witnesses":pr["witnesses"],"references":pr["reference_sha256"],"numeric":pr["numeric"],"precision":pr["precision"],"state":pr["state"]}
        else:
            pr=old["variants"][variant]["stimuli"][kind]
            if pr["diagnostic_qualified"]!=passed:raise ValueError("Frozen impulse control does not pass.")
            prior={"witnesses":pr["witnesses"],"references":old["reference_hashes"][kind],"numeric":pr["exact"],"precision":old["precision"][kind]}
        rows.append((case,o,kind,passed,plan,prior,variant))
    return rows


def same_capture(a,b):
    return all(v.tobytes()==w.tobytes() for v,w in zip(a,b,strict=True))


def measure(case,obs,kind,expected,plan,prior,mode):
    rate,mapping=plan["selection"];factor=rate//48000
    x=sustained.new_inputs()[kind] if kind.startswith("multitone") else scalar.inputs_for(plan)[kind]
    source=feedback.shaped_source(case,obs,rate,mapping,"all");js={}
    for k,src in (("J",rates.diagnostic_source(case,obs,rate,mapping)),("C",source),
                  ("S",holdout.reference_source(case,obs,rate,mapping))):
        js[k],_=native.js_render(src,x,factor)
    hashes={k:direct.trace_hash(v) for k,v in js.items()}
    if hashes!=prior["references"]:raise ValueError("Frozen independent reference hashes differ.")
    f,refs,ratios=direct.nominal_reference(case)
    if scalar.planner.ref_hashes((f,refs,ratios))!=plan["reference"]:raise ValueError("Frozen nominal reference changed.")
    records=[];first_d=None;first_id=None
    for candidate in ("unbounded",*VARIANTS):
        row={"variant":candidate}
        try:
            bounded=candidate!="unbounded"
            cap,debt=VARIANTS[candidate] if bounded else (None,None)
            harness=bounded_harness(mode,factor,cap,debt) if bounded else bits.bit_harness(mode,factor)
            runner=capture if bounded else bits.capture
            with native.native_executable(source,rate,harness=harness) as (exe,identity):
                if first_id is not None and any(identity[k]!=first_id[k] for k in ("source_sha256","generated_cpp_sha256","generated_header_sha256","compiler")):
                    raise ValueError("Bounded mode changed upstream identity.")
                if first_id is None:first_id=identity
                raw=runner(exe,x);a,d,e,b=raw[:4]
                if first_d is not None and d.tobytes()!=first_d.tobytes():raise ValueError("Bounded mode changed pre-output sums.")
                if first_d is None:first_d=d
                wit=policy.compare_witness(a,d,e,b,prior["witnesses"] if not bounded else None)
                if bounded:
                    if not replay_matches(raw,mode,cap,debt):raise ValueError("Independent bounded quantizer replay differs.")
                    negative_bit=control(raw,mode,cap,debt)
                    residue=raw[4];flags=raw[5]
                    cap_ok=bool(np.all(abs(e-d)<=cap) and not np.any(flags[:,2]) and np.max(abs(residue))<=4*cap)
                    witness={"corrections":int(np.count_nonzero(flags[:,0])),"saturations":int(np.count_nonzero(flags[:,1])),
                             "impossible":int(np.count_nonzero(flags[:,2])),"state_peak":float(np.max(abs(residue))),
                             "output_deviation_peak":float(np.max(abs(e-d))),"cap_ok":cap_ok,
                             "debt_sha256":direct.trace_hash(residue),"flags_sha256":bits.sha256(flags.tobytes()).hexdigest()}
                else:
                    bits.require_replay(mode,d,b);negative_bit=bits.corrupted_bits_control(mode,a,d,b)
                    witness={"cap_ok":True,"output_deviation_peak":float(np.max(abs(e-d)))}
                if not negative_bit["decimal_refused"] or not negative_bit["replay_refused"]:raise ValueError("Bit corruption not detected.")
                blocks=direct.partition(len(x));part=runner(exe,x,blocks);fresh=runner(exe,x);reset=runner(exe,x,blocks,True)
                state={"partition_equal":same_capture(raw,part),"fresh_equal":same_capture(raw,fresh),
                       "negative_difference":poly.peak(e,reset[2])}
                state["qualified"]=bool(state["partition_equal"] and state["fresh_equal"] and state["negative_difference"]>1e-6)
            m=numeric.numerical(e,js,kind,case,obs,rate,mapping,f,refs);prec=prior["precision"]
            qual=bool(numeric.gate(m,"diagnostic") and prec["precision_ok"] and prec.get("spectral_ok",True) and state["qualified"] and witness["cap_ok"])
            qual_j=bool(numeric.gate(m,"original") and prec["precision_ok"] and prec.get("spectral_ok",True) and state["qualified"] and witness["cap_ok"])
            if not bounded and (m!=prior["numeric"] or qual!=expected or ("state" in prior and state!=prior["state"])):
                raise ValueError("Frozen unbounded numeric/state disposition differs.")
            row.update(status="measured",identity=identity,witnesses=wit,bounded=witness,bit_negative=negative_bit,
                       state=state,numeric=m,qualified=qual,original_reference_qualified=qual_j)
        except (ValueError,RuntimeError,OSError,subprocess.SubprocessError,np.linalg.LinAlgError) as exc:
            row.update(status="blocked",reason=str(exc),qualified=False)
        records.append(row)
    return records


def run(plan,scalar_path,sustained_path,attribution_path):
    rows=[]
    for c,o,k,passed,p,pr,mode in load_prior(plan,scalar_path,sustained_path,attribution_path):
        row={"network":c.name,"output":o,"stimulus":k,"selection":p["selection"],"mode":mode,"prior_qualified":passed}
        try:
            records=measure(c,o,k,passed,p,pr,mode)
            row.update(status="measured" if all(v["status"]=="measured" for v in records) else "incomplete",variants=records)
        except (ValueError,RuntimeError,OSError,subprocess.SubprocessError,np.linalg.LinAlgError) as exc:
            row.update(status="blocked",reason=str(exc),variants=[])
        rows.append(row)
    summary={}
    for v in ("unbounded",*VARIANTS):
        pairs=[(row,next((x for x in row["variants"] if x["variant"]==v),{})) for row in rows]
        targets=sum(x.get("qualified",False) for row,x in pairs if not row["prior_qualified"])
        controls=sum(x.get("qualified",False) for row,x in pairs if row["prior_qualified"])
        summary[v]={"targets_recovered":targets,"controls_preserved":controls,"complete_pass":targets==2 and controls==12}
    return {"scope":"bounded output stage diagnostic, no product admission","attribution_sha256":ATTRIBUTION_SHA,
            "status":"measured" if all(r["status"]=="measured" for r in rows) else "incomplete","rows":rows,"summary":summary}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for a in ("plan","scalar","sustained","attribution"):p.add_argument("--"+a,type=Path,required=True)
    a=p.parse_args();r=run(a.plan,a.scalar,a.sustained,a.attribution)
    print(json.dumps(r,indent=2,allow_nan=False));raise SystemExit(0 if r["status"]=="measured" else 1)
