"""Shared one-state/two-state tuple diagnostic, preserving scalar trace order."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

import numpy as np

from scripts import check_native_quantization_feedback as feedback
from scripts import check_native_polyphase_host as native
from scripts import check_nominal_rate_fidelity as rates
from scripts import check_oversampled_host_fidelity as direct
from scripts import check_polyphase_host_fidelity as poly
from scripts import check_native_physical_state_precision as physical

PRIOR_SHA="50e26b1964a2b3943df30fafeaa973d88cb18c706e17dca267bf0d1579eb7170"


def split_scalar(source,order):
    """Identify one proven recurrence prefix and the output-local suffix."""
    lines=source.splitlines()
    if lines[1]!="fun filter_sample(x:real, setting:real) : real {":
        raise ValueError("Unexpected scalar function boundary.")
    first=next(i for i,x in enumerate(lines) if x.startswith("  val "))
    mem=lines[2:first]
    if mem.count("  mem output_residual;")!=1:
        raise ValueError("Unexpected scalar residual state.")
    memory=[x for x in mem if x!="  mem output_residual;"]
    boundary="  val a0_r_e = " if order==1 else "  val a3_r_e = "
    end=[i for i,x in enumerate(lines) if x.startswith(boundary)]
    if len(end)!=1:
        raise ValueError("Unexpected ordered state boundary.")
    prefix=lines[first:end[0]+1]
    update=next(i for i,x in enumerate(lines) if x.startswith("  state") and " = " in x)
    last=next(i for i,x in enumerate(lines) if x=="  previous_input = x;")
    tail=next(i for i,x in enumerate(lines) if x=="  return scalar_out;")
    if not (end[0]<update<=last<tail):
        raise ValueError("Invalid scalar observation boundary.")
    observation=lines[end[0]+1:update];updates=lines[update:last+1];residual=lines[last+1:tail]
    if not all(x.startswith("  val ") for x in observation):
        raise ValueError("Unexpected observation side effect.")
    expected_updates=2*order+1
    if len(updates)!=expected_updates or not all(x.startswith("  state") for x in updates[:-1]):
        raise ValueError("Unexpected state update.")
    if residual[-1]!="  output_residual = new_residual;":
        raise ValueError("Unexpected residual update.")
    return memory,prefix,observation,updates,residual


def rename_suffix(lines,output):
    names=[m.group(1) for line in lines if (m:=re.match(r"  val ([A-Za-z_]\w*) = ",line))]
    if len(names)!=len(set(names)) or "scalar_out" not in names:
        raise ValueError("Unexpected output-local definitions.")
    rename={key:f"o_{output}_{key}" for key in names+["output_residual"]}
    token=re.compile(r"\b[A-Za-z_]\w*\b")
    return [token.sub(lambda m:rename.get(m.group(),m.group()),line) for line in lines]


def shared_source(case,rate,mode="ordinary"):
    if mode not in rates.MODES:raise ValueError("Frozen mapping required.")
    order=1 if case.inductance is None else 2
    parts={o:split_scalar(feedback.shaped_source(case,o,rate,mode,"all"),order) for o in case.outputs}
    memory,prefix,_,updates,_=parts[case.outputs[0]]
    for mem,pref,_,up,_ in parts.values():
        if mem!=memory or pref!=prefix or up!=updates:
            raise ValueError("Scalar state recurrences are not identical.")
    lines=[f"// Shared diagnostic physical state {case.name} {rate} Hz {mode}.",
           "fun filter_multi(x:real, setting:real) {",*memory,
           *[f"  mem o_{o}_output_residual;" for o in case.outputs],*prefix]
    residuals=[]
    for out,(_,_,obs,_,res) in parts.items():
        renamed=rename_suffix(obs+res,out)
        lines.extend(renamed[:len(obs)]);residuals.extend(renamed[len(obs):])
    lines.extend(updates);lines.extend(residuals)
    lines.extend(["  return ("+", ".join(f"o_{o}_scalar_out" for o in case.outputs)+");","}",
                  "fun process(x:real) : real { val ("+", ".join("v_"+o for o in case.outputs)+") = filter_multi(x,1.0); return v_"+case.outputs[0]+"; }",
                  "fun noteOn(note:int, velocity:int, channel:int) {}",
                  "fun noteOff(note:int, channel:int) {}",
                  "fun controlChange(control:int, value:int, channel:int) {}"])
    return "\n".join(lines)+"\n"


def shared_harness(factor,count):
    scalar=feedback.host_harness(factor,"all")
    if scalar.count("struct Host {")!=1 or factor not in (4,8) or count not in (2,3):
        raise ValueError("Unexpected frozen shared host.")
    prefix=scalar.split("struct Host {")[0]
    getters=", ".join(f"Circuit_filter_multi_ret_{i}(ctx)" for i in range(count))
    return prefix+f"""constexpr int N={count};
static size_t calls=0;
struct Host {{
  Circuit_filter_multi_type ctx{{}};
  std::array<float,65> xhist{{}};
  std::array<std::array<float,H>,N> yhist{{}};
  int xi=0, yi=0;
  std::array<double,N> output_residual{{}};
  double input_residual=0.;
  std::array<float,N> process(float x) {{
    xhist[xi]=x;
    std::array<double,N> out{{}};
    for(int p=0;p<L;++p){{
      double interp=0.;
      int j=xi;
      for(int k=p;k<H;k+=L){{
        interp += (static_cast<double>(taps[k])*static_cast<double>(L))*static_cast<double>(xhist[j]);
        j=(j+64)%65;
      }}
      const double adjusted_input=interp+input_residual;
      const float kernel_input=static_cast<float>(adjusted_input);
      input_residual=adjusted_input-static_cast<double>(kernel_input);
      Circuit_filter_multi(ctx,kernel_input,1.f);
      ++calls;
      const std::array<float,N> y={{{getters}}};
      for(int c=0;c<N;++c){{
        yhist[c][yi]=y[c];
        if(p==0){{
          int v=yi;
          for(int k=0;k<H;++k){{
            out[c] += static_cast<double>(taps[k])*static_cast<double>(yhist[c][v]);
            v=(v+H-1)%H;
          }}
        }}
      }}
      yi=(yi+1)%H;
    }}
    xi=(xi+1)%65;
    std::array<float,N> result{{}};
    for(int c=0;c<N;++c){{
      const double adjusted_output=out[c]+output_residual[c];
      const float scalar_output=static_cast<float>(adjusted_output);
      output_residual[c]=adjusted_output-static_cast<double>(scalar_output);
      result[c]=scalar_output;
    }}
    return result;
  }}
}};
int main(){{
  Host host{{}};
  char token[128];
  while(std::scanf("%127s",token)==1){{
    if(std::strcmp(token,"|")==0)continue;
    if(std::strcmp(token,"!")==0){{host=Host{{}};continue;}}
    char* end=nullptr;
    float x=std::strtof(token,&end);
    if(end==token || *end || !std::isfinite(x))return 3;
    auto y=host.process(x);
    for(int c=0;c<N;++c){{
      if(!std::isfinite(y[c]))return 4;
      std::printf(c==N-1?"%.10g\\n":"%.10g ",y[c]);
    }}
  }}
  std::fprintf(stderr,"calls %zu\\n",calls);
  return 0;
}}
"""


def shared_native_render(exe,x,count,factor,blocks=None,reset=False):
    x=poly.finite_vector(x)
    if len(x)>65536:
        raise ValueError("Bounded input required.")
    sizes=direct.checked_blocks(len(x),blocks)
    tokens=[];offset=0
    for length in sizes:
        tokens.append("!" if reset else "|")
        tokens.extend(format(v,".17g") for v in x[offset:offset+length])
        offset+=length
    result=subprocess.run([str(exe)],input="\n".join(tokens)+"\n",text=True,capture_output=True,timeout=30)
    if result.returncode or result.stderr.strip()!=f"calls {len(x)*factor}":
        raise ValueError("Shared native call count or exit changed.")
    values=np.asarray([[float(v) for v in line.split()] for line in result.stdout.splitlines()],dtype=float)
    if values.shape!=(len(x),count) or not np.isfinite(values).all():
        raise ValueError("Incomplete native shared observation trace.")
    return values.T


def shared_js_render(source,x,factor,count):
    high=poly.interpolate(x,factor)
    with TemporaryDirectory(prefix="c2d-shared-js-") as tmp:
        path=Path(tmp)/"Circuit.vult";path.write_text(source)
        js=subprocess.check_output([native.COMPILER,"-jscode",path],timeout=30)
    samples=subprocess.check_output(["node","-e","""
const {kernel,input,count} = JSON.parse(require('node:fs').readFileSync(0,'utf8'));
const engine={abs:Math.abs,exp:Math.exp};
new Function(kernel).call(engine);
const ctx=engine.Circuit_filter_multi_init();
const out=[];let calls=0;
for(const v of input){
  engine.Circuit_filter_multi(ctx,v,1);calls++;
  out.push(Array.from({length:count},(_,c)=>engine['Circuit_filter_multi_ret_'+c](ctx)));
}
console.log(JSON.stringify({calls,out}));
"""],input=json.dumps({"kernel":js.decode(),"input":list(high),"count":count}).encode(),timeout=45)
    result=json.loads(samples);values=np.asarray(result["out"],dtype=float)
    if result["calls"]!=len(high) or values.shape!=(len(high),count) or not np.isfinite(values).all():
        raise ValueError("Invalid compiled shared response or call count.")
    return np.stack([poly.decimate(values[:,i],factor) for i in range(count)]),sha256(js).hexdigest()

INDEPENDENT_SHA="1eb31f333c391729e1990c1e6c5d64507be39955e8fab4ff58c68dd60823e7f0"
from scripts import check_native_independent_reference as independent
from scripts import check_native_adaptive_rate as adaptive


def prior_map(path,alternative):
    old_raw=Path(path).read_bytes();new_raw=Path(alternative).read_bytes()
    if sha256(old_raw).hexdigest()!=PRIOR_SHA or sha256(new_raw).hexdigest()!=INDEPENDENT_SHA:
        raise ValueError("Expected the exact frozen scalar and alternative reference reports.")
    old=json.loads(old_raw);new=json.loads(new_raw)
    old_n={r["network"]:r for r in old["networks"]};new_n={r["network"]:r for r in new["networks"]}
    if (old["status"]!="measured" or new["status"]!="measured" or new["original_qualified"]!=36 or
        new["alternative_qualified"]!=40 or set(old_n)!=set(new_n) or set(old_n)!={c.name for c in rates.population()}):
        raise ValueError("Frozen cohort incomplete.")
    for case in rates.population():
        prev=old_n[case.name];alt=new_n[case.name]
        if prev["selection"]!=alt["selection"] or prev["selection"]!=[192000 if case.inductance is None else 384000,"ordinary"]:
            raise ValueError("Frozen common selection changed.")
        if [o["output"] for o in prev["outputs"]]!=list(case.outputs) or [o["output"] for o in alt["outputs"]]!=list(case.outputs):
            raise ValueError("Frozen output order differs.")
    return old_n,new_n


def measure(case,old,new):
    rate,_=old["selection"];factor=rate//48000;count=len(case.outputs)
    impulse=np.zeros(direct.IMPULSE_SAMPLES);impulse[0]=1.
    inputs={"impulse":impulse,"nonimpulse":direct.series_nonimpulse_stimulus()}
    source=shared_source(case,rate)
    harness=shared_harness(factor,count)
    jss={};jshashes={}
    for label,x in inputs.items():
        jss[label],jshashes[label]=shared_js_render(source,x,factor,count)
    if jshashes["impulse"]!=jshashes["nonimpulse"]:
        raise ValueError("Shared compiler hash changed.")
    with native.native_executable(source,rate,harness=harness) as (exe,identity):
        traces={label:shared_native_render(exe,x,count,factor) for label,x in inputs.items()}
        x=inputs["nonimpulse"];blocks=direct.partition(len(x))
        partitioned=shared_native_render(exe,x,count,factor,blocks)
        fresh=shared_native_render(exe,x,count,factor)
        negative=shared_native_render(exe,x,count,factor,blocks,True)
    f,refs,ratios=direct.nominal_reference(case)
    if max(ratios.values())>1.:
        raise ValueError("Original nominal reference refused.")
    rows=[];sum_traces={}
    for i,output in enumerate(case.outputs):
        prev=old["outputs"][i];alt=new["outputs"][i];before=prev["result"]
        original=rates.diagnostic_source(case,output,rate,"ordinary")
        scalar=feedback.shaped_source(case,output,rate,"ordinary","all")
        if sha256(scalar.encode()).hexdigest()!=before["identity"]["source_sha256"]:
            raise ValueError("Frozen scalar source changed.")
        ssource=independent.reference_source(case,output,rate)
        data={};timed={}
        for label,x in inputs.items():
            original_js,_=native.js_render(original,x,factor)
            reference_js,sh=native.js_render(ssource,x,factor)
            altrow=next(z for z in alt["stimuli"] if z["stimulus"]==label)
            if direct.trace_hash(original_js)!=before[label]["original_js_sha256"] or direct.trace_hash(reference_js)!=altrow["S_sha256"] or sh!=altrow["S_compiler_sha256"]:
                raise ValueError("Original or stable reference hash mismatch.")
            candidate=jss[label][i];actual=traces[label][i]
            c_equal=direct.trace_hash(candidate)==before[label]["js_sha256"]
            n_equal=direct.trace_hash(actual)==before[label]["native_sha256"]
            swapped=direct.trace_hash(traces[label][(i+1)%count])!=before[label]["native_sha256"]
            data[label]={"js_sha256":direct.trace_hash(candidate),"native_sha256":direct.trace_hash(actual),
                         "scalar_js_exact":c_equal,"scalar_native_exact":n_equal,"permuted_refused":swapped,
                         "native_vs_candidate_peak":poly.peak(actual,candidate),
                         "native_vs_original_peak":poly.peak(actual,original_js),
                         "candidate_vs_original_peak":poly.peak(candidate,original_js),
                         "candidate_vs_S_peak":poly.peak(candidate,reference_js),
                         "native_vs_S_peak":poly.peak(actual,reference_js)}
            timed[label]={"original":original_js,"native":actual}
        sum_traces[output]=timed
        state={"partition_equal":bool(np.array_equal(traces["nonimpulse"][i],partitioned[i])),
               "fresh_equal":bool(np.array_equal(traces["nonimpulse"][i],fresh[i])),
               "negative_difference":poly.peak(traces["nonimpulse"][i],negative[i])}
        state["qualified"]=state["partition_equal"] and state["fresh_equal"] and state["negative_difference"]>1e-6
        theory=direct.multirate_theory(case,output,f,factor,"ordinary")
        response=direct.dtft(traces["impulse"][i],f,direct.BASE_RATE)
        js_response=direct.dtft(jss["impulse"][i],f,direct.BASE_RATE)
        nfreq=rates.errors(response,theory);cfreq=rates.errors(js_response,theory)
        ntail=float(np.max(abs(traces["impulse"][i][-256:])));ctail=float(np.max(abs(jss["impulse"][i][-256:])))
        nominal=rates.nominal_metrics(f,response*direct.alignment(f,factor),refs[output])
        fundamental=(max(max(d["native_vs_candidate_peak"],d["native_vs_original_peak"]) for d in data.values())<=native.NATIVE_WAVEFORM_V and
                     rates.within_implementation_limits(nfreq) and rates.within_implementation_limits(cfreq) and max(ntail,ctail)<=direct.TAIL_LIMIT and
                     nominal["max_gain_db"]<=rates.BAND_LIMIT[0] and nominal["max_phase_deg"]<=rates.BAND_LIMIT[1] and state["qualified"])
        old_gate=bool(fundamental and max(d["candidate_vs_original_peak"] for d in data.values())<=physical.JS_REFERENCE_LIMIT)
        alternative_gate=bool(fundamental and max(d["candidate_vs_S_peak"] for d in data.values())<=physical.JS_REFERENCE_LIMIT and
                              max(d["native_vs_S_peak"] for d in data.values())<=native.NATIVE_WAVEFORM_V and alt["alternative_qualified"])
        exact=all(d["scalar_js_exact"] and d["scalar_native_exact"] for d in data.values())
        rows.append({"output":output,"raw":data,"state":state,"native_frequency_errors":nfreq,"candidate_frequency_errors":cfreq,
                     "native_tail":ntail,"candidate_tail":ctail,"nominal_metrics":nominal,"scalar_exact":exact,
                     "original_qualified":old_gate,"original_status_match":old_gate==prev["qualified"],"alternative_qualified":alternative_gate,
                     "alternative_status_match":alternative_gate==alt["alternative_qualified"],
                     "qualified":bool(exact and state["qualified"] and old_gate==prev["qualified"] and alternative_gate==alt["alternative_qualified"] and
                                      all(d["permuted_refused"] for d in data.values()))})
    aggregate=adaptive.conservation(sum_traces,inputs,factor,case.outputs)
    shared_js_sum={}
    for label,x in inputs.items():
        wire=poly.decimate(poly.interpolate(x,factor),factor)
        error=poly.peak(np.sum(jss[label],axis=0),wire)
        shared_js_sum[label]={"error":error,"qualified":error<=count*physical.JS_REFERENCE_LIMIT}
    return {"network":case.name,"selection":old["selection"],"identity":identity,"js_compiler_sha256":jshashes["impulse"],
            "kernel_calls":{"impulse":len(inputs["impulse"])*factor,"nonimpulse":len(inputs["nonimpulse"])*factor},
            "fir_multiplies_per_base_frame":{"scalar":2*count*len(direct.taps(factor)),"shared":(count+1)*len(direct.taps(factor))},
            "state_recurrences_per_internal_sample":{"scalar":count,"shared":1},
            "status":"measured","outputs":rows,"conservation":aggregate,"shared_js_sum":shared_js_sum,
            "qualified":bool(all(x["qualified"] for x in rows) and aggregate==old["conservation"] and
                             all(x["qualified"] for x in shared_js_sum.values()))}


def run(path,alternative):
    prev,new=prior_map(path,alternative);rows=[]
    for case in rates.population():
        try:rows.append(measure(case,prev[case.name],new[case.name]))
        except (ValueError,RuntimeError,OSError,subprocess.SubprocessError,np.linalg.LinAlgError) as exc:
            rows.append({"network":case.name,"status":"blocked","reason":str(exc),"qualified":False,
                         "outputs":[{"output":o,"qualified":False,"status":"blocked"} for o in case.outputs]})
    return {"scope":"shared physical state multi-observation diagnostic; historical statuses retained",
            "prior_sha256":PRIOR_SHA,"independent_sha256":INDEPENDENT_SHA,
            "status":"measured" if all(n["status"]=="measured" for n in rows) else "incomplete",
            "qualified":all(n["qualified"] for n in rows),"networks":rows}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--prior",required=True,type=Path)
    p.add_argument("--alternative",required=True,type=Path);args=p.parse_args()
    report=run(args.prior,args.alternative);print(json.dumps(report,indent=2,allow_nan=False))
    raise SystemExit(0 if report["status"]=="measured" else 1)
