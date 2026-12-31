"""Prospective scalar residual feedback on the widened native host."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess

import numpy as np

from scripts import check_nominal_rate_fidelity as rates
from scripts import check_oversampled_host_fidelity as direct
from scripts import check_native_polyphase_host as native
from scripts import check_native_host_precision_attribution as attribution
from scripts import check_native_physical_state_precision as physical


PRIOR_SHA="ec001453aa2b66f26ebc80944db7bc9151a880486fef6f78cbd2eb2b51fb2025"
VARIANTS=("input","kernel","output","all")
FORM="ordered_two_word"


def prior_map(path):
    raw=Path(path).read_bytes()
    if sha256(raw).hexdigest()!=PRIOR_SHA:
        raise ValueError("Expected exact checkpoint 110 physical-state report.")
    data=json.loads(raw)
    rows={(r["family"],r["output"],r["rate"],r["mode"]):r for r in data["cases"]}
    if data["status"]!="measured" or len(rows)!=15 or set(rows)!=set(native.SPOTS):
        raise ValueError("Incomplete prior ordered-state population.")
    return rows


def replace_once(source,old,new):
    if source.count(old)!=1:
        raise ValueError("Unexpected arithmetic source boundary.")
    return source.replace(old,new,1)


def shaped_source(case,output,rate,mode,variant):
    if variant not in VARIANTS:
        raise ValueError("Explicit residual-feedback variant required.")
    source=physical.candidate_source(case,output,rate,mode,FORM)
    if variant not in ("kernel","all"):
        return source
    # Only round the final scalar observation, not the physical state.
    matches=list(re.finditer(r"(?m)^  return ([A-Za-z_]\w*) \+ ([A-Za-z_]\w*);$",source))
    if len(matches)!=1:
        raise ValueError("Expected exactly one ordered-pair scalar observation.")
    hi,lo=matches[0].groups()
    source=replace_once(source,"  mem previous_input;","  mem previous_input;\n  mem output_residual;")
    original=f"  return {hi} + {lo};"
    replacement=f"""  val feedback_low = {lo} + output_residual;
  val scalar_out = {hi} + feedback_low;
  val recovered_low = scalar_out - {hi};
  val recovered_high = scalar_out - recovered_low;
  val high_error = {hi} - recovered_high;
  val low_error = feedback_low - recovered_low;
  val new_residual = high_error + low_error;
  output_residual = new_residual;
  return scalar_out;"""
    return replace_once(source,original,replacement)


def host_harness(factor,variant):
    if variant not in VARIANTS:
        raise ValueError("Explicit residual-feedback variant required.")
    original=attribution.precision_harness(factor,physical.HOST)
    source=original
    if variant in ("input","all"):
        source=replace_once(source,"  int xi=0, yi=0;","  int xi=0, yi=0;\n  double input_residual=0.;")
        source=replace_once(source,
            "      float y=wire ? static_cast<float>(interp) : Circuit_filter_sample(ctx,static_cast<float>(interp),1.f);",
            """      const double adjusted_input=interp+input_residual;
      const float kernel_input=static_cast<float>(adjusted_input);
      input_residual=adjusted_input-static_cast<double>(kernel_input);
      float y=wire ? kernel_input : Circuit_filter_sample(ctx,kernel_input,1.f);""")
    if variant in ("output","all"):
        source=replace_once(source,"  int xi=0, yi=0;","  int xi=0, yi=0;\n  double output_residual=0.;")
        source=replace_once(source,"    return static_cast<float>(out);",
            """    const double adjusted_output=out+output_residual;
    const float scalar_output=static_cast<float>(adjusted_output);
    output_residual=adjusted_output-static_cast<double>(scalar_output);
    return scalar_output;""")
    return source


def factory(variant):
    def executable(source,rate):
        return native.native_executable(source,rate,harness=host_harness(rate//direct.BASE_RATE,variant))
    return executable


def evaluate(case,output,rate,mode,variant,f,ref,ratio,original_js):
    source=shaped_source(case,output,rate,mode,variant)
    return physical.compare_candidate(case,output,rate,mode,FORM,f,ref,ratio,original_js,
                                      source_override=source,executable_override=factory(variant))


def run(prior):
    nominal={case.family:case for case in rates.population() if case.draw==0}
    refs={name:direct.nominal_reference(case) for name,case in nominal.items()}
    rows=[]
    for name,output,rate,mode in native.SPOTS:
        row={"family":name,"output":output,"rate":rate,"mode":mode,"alternatives":{}}
        case=nominal[name]
        f,reference,ratios=refs[name]
        try:
            original=rates.diagnostic_source(case,output,rate,mode)
            impulse=np.zeros(direct.IMPULSE_SAMPLES);impulse[0]=1.
            i,ih=native.js_render(original,impulse,rate//direct.BASE_RATE)
            n,nh=native.js_render(original,direct.series_nonimpulse_stimulus(),rate//direct.BASE_RATE)
            if ih!=nh:
                raise ValueError("Original JS identity changed.")
            original_js=(i,n,ih)
            baseline=physical.compare_candidate(case,output,rate,mode,FORM,f,reference[output],ratios[output],original_js)
            row["baseline"]=baseline
            row["baseline_matches"]=baseline==prior[name,output,rate,mode][FORM]
        except (ValueError,RuntimeError,OSError,subprocess.SubprocessError,np.linalg.LinAlgError) as exc:
            row.update(baseline={"status":"blocked","reason":str(exc)},baseline_matches=False,status="incomplete")
            for variant in VARIANTS:
                row["alternatives"][variant]={"status":"blocked","reason":"Missing baseline control."}
            rows.append(row)
            continue
        for variant in VARIANTS:
            try:
                value=evaluate(case,output,rate,mode,variant,f,reference[output],ratios[output],original_js)
                if rate==48000 and variant in ("input","output"):
                    unchanged=all(value[k]["native_sha256"]==baseline[k]["native_sha256"] for k in ("impulse","nonimpulse"))
                    value["factor_one_unchanged"]=unchanged
                    if not unchanged:
                        value["status"]="incomplete"
                row["alternatives"][variant]=value
            except (ValueError,RuntimeError,OSError,subprocess.SubprocessError,np.linalg.LinAlgError) as exc:
                row["alternatives"][variant]={"status":"blocked","reason":str(exc)}
        row["status"]="measured" if row["baseline_matches"] and all(row["alternatives"][v]["status"]=="measured" for v in VARIANTS) else "incomplete"
        rows.append(row)
    state=[]
    for variant in VARIANTS:
        for name,output,factor,mode in direct.STATE_SPOTS:
            row={"variant":variant,"family":name,"output":output,"factor":factor,"mode":mode}
            def sf(case,out,rate,m):
                return shaped_source(case,out,rate,m,variant)
            try:
                row.update(native.state_witness(nominal[name],output,factor,mode,
                                                executable=factory(variant),source_function=sf))
            except (ValueError,RuntimeError,OSError,subprocess.SubprocessError,np.linalg.LinAlgError) as exc:
                row.update(status="blocked",reason=str(exc))
            state.append(row)
    complete=all(r["status"]=="measured" for r in (*rows,*state))
    return {"scope":"scalar quantization residual feedback; no product admission",
            "status":"measured" if complete else "incomplete","population":len(rows),
            "prior_report_sha256":PRIOR_SHA,"variants":list(VARIANTS),"cases":rows,"state":state}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--prior",required=True)
    result=run(prior_map(p.parse_args().prior))
    print(json.dumps(result,indent=2,allow_nan=False))
    raise SystemExit(0 if result["status"]=="measured" else 1)


if __name__=="__main__":
    main()
