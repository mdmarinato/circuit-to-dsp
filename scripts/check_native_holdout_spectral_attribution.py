"""Actual joint-host residual layers; retain all original frequency dispositions."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

import numpy as np

from scripts import check_native_adaptive_holdout as holdout
from scripts import check_native_holdout_tail as tail
from scripts import check_native_inductor_spectral_attribution as spectral
from scripts import check_native_polyphase_host as native
from scripts import check_native_quantization_feedback as feedback
from scripts import check_nominal_rate_fidelity as rates
from scripts import check_oversampled_host_fidelity as direct
from scripts import check_polyphase_host_fidelity as poly

OLD_SHA="14db790de14acaf48e529c8ff0d331f9242354ee1cee833e9d32fffe41034f8b"
TAIL_SHA="71903e4e00e664a62a866d80b08916cef75a9e05bd90bf8eda444ee91591277d"
SPOTS=(
    ("holdout_rlc_high_moderate:0","L","old",False),
    ("holdout_rlc_high_narrow:0","L","old",False),
    ("holdout_rlc_high_moderate:0","R","old",True),
    ("holdout_rlc_high_narrow:0","R","old",True),
    ("holdout_rlc_low_moderate:0","C","tail",False),
    ("holdout_rlc_low_moderate:0","R","tail",True),
    ("holdout_rlc_low_broad:0","C","tail",True),
)
LAYERS=("J","I0","I1","K","D","A")


def exact_report(path,expected):
    raw=Path(path).read_bytes()
    if sha256(raw).hexdigest()!=expected:raise ValueError("Frozen report hash changed.")
    return json.loads(raw)


def prior_map(old_path,tail_path):
    old=exact_report(old_path,OLD_SHA);extended=exact_report(tail_path,TAIL_SHA)
    nets={r["network"]:r for r in old["networks"]};tails={r["network"]:r for r in extended["decks"]}
    if len(nets)!=13 or len(tails)!=2 or sum(len(n["outputs"]) for n in nets.values())!=35:
        raise ValueError("Frozen report population differs.")
    result={}
    for name,o,kind,passed in SPOTS:
        if kind=="old":
            n=nets[name];r=next(x for x in n["outputs"] if x["output"]==o)
            p=r["original"]["result"]
            hashes={"J":p["impulse"]["js_sha256"],"A":p["impulse"]["native_sha256"],
                    "S":next(x["S_sha256"] for x in r["alternative"] if x["stimulus"]=="impulse")}
            compiler=p["js_compiler_sha256"];identity=p["identity"]
            expected=p["native_frequency_ok"];rate,mode=n["selection"];samples=direct.IMPULSE_SAMPLES
            original=r["original"]["qualified"];alternative=r["alternative_qualified"]
        else:
            n=tails[name];r=next(x for x in n["outputs"] if x["output"]==o)
            hashes={"J":r["raw_hashes"]["C"],"A":r["raw_hashes"]["N"],"S":r["raw_hashes"]["S"]}
            compiler=r["candidate_compiler_sha256"];identity=r["identity"]
            expected=r["metrics"]["N"]["frequency_ok"];rate,mode=n["rate"],n["mode"];samples=extended["extended_samples"]
            original=r["extended_original_impulse_qualified"];alternative=r["extended_alternative_impulse_qualified"]
        if rate!=384000 or expected!=passed or r["status"]!="measured" or samples not in (8192,32768):
            raise ValueError("Frozen frequency disposition changed.")
        result[(name,o)]={"hashes":hashes,"compiler":compiler,"identity":identity,"frequency_gate":passed,
                          "rate":rate,"mode":mode,"samples":samples,"source_evidence":kind,
                          "previous_original_qualified":original,"previous_alternative_qualified":alternative}
    return result


def capture_harness(factor):
    if factor!=8:raise ValueError("Frozen capture factor differs.")
    base=feedback.host_harness(factor,"all")
    prefix=base.split("int main(int argc,char**argv){")[0]
    if base.count("int main(int argc,char**argv){")!=1:
        raise ValueError("Unexpected scalar host entry boundary.")
    prefix=feedback.replace_once(prefix,"float process(float x, bool wire) {",
        "float process(float x, bool wire, std::array<double,L>& prein, std::array<float,L>& hin, std::array<float,L>& hout, double& preout) {")
    prefix=feedback.replace_once(prefix,"      yhist[yi]=y;",
        "      prein[p]=interp; hin[p]=kernel_input; hout[p]=y;\n      yhist[yi]=y;")
    prefix=feedback.replace_once(prefix,"    const double adjusted_output=out+output_residual;",
        "    preout=out;\n    const double adjusted_output=out+output_residual;")
    return prefix+"""int main(){
  Host host{};
  char token[128];
  while(std::scanf("%127s",token)==1){
    char* end=nullptr;
    float x=std::strtof(token,&end);
    if(end==token || *end || !std::isfinite(x))return 3;
    std::array<double,L> prein{};std::array<float,L> hin{},hout{};double preout=0.;
    float y=host.process(x,false,prein,hin,hout,preout);
    if(!std::isfinite(y)||!std::isfinite(preout))return 4;
    std::printf("%.10g %.17g",y,preout);
    for(int p=0;p<L;++p){
      if(!std::isfinite(prein[p])||!std::isfinite(hin[p])||!std::isfinite(hout[p]))return 4;
      std::printf(" %.17g %.10g %.10g",prein[p],hin[p],hout[p]);
    }
    std::printf("\\n");
  }
  return 0;
}
"""


def capture(exe,x,factor):
    if factor!=8 or len(x) not in (8192,32768):
        raise ValueError("Frozen capture scope required.")
    data=subprocess.check_output([str(exe)],input="\n".join(format(v,".17g") for v in x)+"\n",text=True,timeout=60)
    rows=np.asarray([[float(v) for v in line.split()] for line in data.splitlines()],dtype=float)
    if rows.shape!=(len(x),2+factor*3) or not np.isfinite(rows).all():
        raise ValueError("Incomplete actual native capture.")
    high=rows[:,2:].reshape(len(x),factor,3)
    return {"A":rows[:,0],"D":rows[:,1],"pre":high[:,:,0].reshape(-1),
            "H":high[:,:,1].astype(np.float32).reshape(-1).astype(float),
            "native_high":high[:,:,2].astype(np.float32).reshape(-1).astype(float)}


def replay_rounding(values):
    """Replay exactly the observed first-order scalar rounding boundary."""
    residual=0.;output=np.empty(len(values),dtype=np.float32)
    for i,value in enumerate(values):
        adjusted=float(value)+residual
        rounded=np.float32(adjusted)
        output[i]=rounded
        residual=adjusted-float(rounded)
    return output


def layer_metrics(traces,theory,f):
    spectra={name:direct.dtft(v,f,direct.BASE_RATE) for name,v in traces.items()}
    metrics={name:spectral.metrics_with_frequencies(v,theory,f)[0] for name,v in spectra.items()}
    _,gidx,pidx=spectral.metrics_with_frequencies(spectra["A"],theory,f)
    residuals={"J_minus_T":spectra["J"]-theory}
    residuals.update({f"{a}_minus_{b}":direct.dtft(traces[a]-traces[b],f,direct.BASE_RATE)
                      for b,a in zip(LAYERS[:-1],LAYERS[1:],strict=True)})
    total=spectra["A"]-theory;reconstructed=sum(residuals.values())
    closure=float(np.max(abs(total-reconstructed)/(1e-12+1e-8*abs(total))))
    worst=[]
    for metric,i in (("gain",gidx),("phase",pidx)):
        extended={}
        for name in (*LAYERS,"Q","S"):
            value=spectral.extended_dft(traces[name],f[i])
            if value is None:raise ValueError("Extended DFT precision unavailable.")
            extended[name]=float(abs(value-spectra[name][i]))
        worst.append({"metric":metric,"frequency_hz":float(f[i]),"theory":spectral.complex_pair(theory[i]),
                      "responses":{name:spectral.complex_pair(v[i]) for name,v in spectra.items()},
                      "contributions":{name:spectral.complex_pair(v[i]) for name,v in residuals.items()},
                      "total":spectral.complex_pair(total[i]),"extended_dft_difference":extended})
    return {"metrics":metrics,"worst":worst,"closure_ratio":closure,"closure_passed":closure<=1.}


def measure(case,out,prior):
    rate=prior["rate"];factor=rate//48000;mode=prior["mode"]
    x=np.zeros(prior["samples"]);x[0]=1.
    source=feedback.shaped_source(case,out,rate,mode,"all")
    high=poly.interpolate(x,factor)
    jh,jhash=rates.render_filter(source,high)
    j=poly.decimate(jh,factor)
    with native.native_executable(source,rate,harness=capture_harness(factor)) as (exe,identity):
        observed=capture(exe,x,factor)
    if any(identity[k]!=prior["identity"][k] for k in ("source_sha256","generated_cpp_sha256","generated_header_sha256","compiler")):
        raise ValueError("Instrumented compiled kernel identity changed.")
    i0h,i0hash=rates.render_filter(source,observed["pre"])
    i1h,i1hash=rates.render_filter(source,observed["H"])
    stable,_=native.js_render(holdout.reference_source(case,out,rate,mode),x,factor)
    if not jhash==i0hash==i1hash==prior["compiler"]:
        raise ValueError("Candidate JS compiler identity changed.")
    t={"J":j,"I0":poly.decimate(i0h,factor),"I1":poly.decimate(i1h,factor),
       "K":poly.decimate(observed["native_high"],factor),"D":observed["D"],"A":observed["A"],
       "Q":j.astype(np.float32).astype(float),"S":stable}
    matches=all(direct.trace_hash(t[k])==prior["hashes"][k] for k in ("J","A","S"))
    input_exact=replay_rounding(observed["pre"]).tobytes()==observed["H"].astype(np.float32).tobytes()
    output_exact=replay_rounding(observed["D"]).tobytes()==observed["A"].astype(np.float32).tobytes()
    f=rates.frequency_grid(case);theory=direct.multirate_theory(case,out,f,factor,mode)
    result=layer_metrics(t,theory,f)
    gate_match=bool(result["metrics"]["A"]["frequency_gate"]==prior["frequency_gate"])
    return {"status":"measured" if matches and input_exact and output_exact and gate_match and result["closure_passed"] else "incomplete",
            "previous":prior,"identity":identity,"prior_hashes_match":matches,
            "exact_input_rounding":input_exact,"exact_output_rounding":output_exact,"frequency_gate_match":gate_match,
            "capture_counts":{"base":len(x),"high":len(observed["H"])},"js_compiler_sha256":jhash,
            "hashes":{k:direct.trace_hash(v) for k,v in t.items()},
            "high_hashes":{"original":direct.trace_hash(high),"pre":direct.trace_hash(observed["pre"]),
                           "H":direct.trace_hash(observed["H"]),"native_high":direct.trace_hash(observed["native_high"])},
            "peaks":{f"{a}_minus_{b}":poly.peak(t[a],t[b]) for b,a in zip(LAYERS[:-1],LAYERS[1:],strict=True)},
            **result}


def run(old_path,tail_path):
    prior=prior_map(old_path,tail_path);cases={c.name:c for c in holdout.population()};rows=[]
    for name,out,_,_ in SPOTS:
        row={"network":name,"output":out}
        try:row.update(measure(cases[name],out,prior[name,out]))
        except (ValueError,RuntimeError,OSError,subprocess.SubprocessError,np.linalg.LinAlgError) as exc:
            row.update(status="blocked",reason=str(exc))
        rows.append(row)
    return {"scope":"actual joint-host spectral residual attribution; no alternate qualification","old_sha256":OLD_SHA,"tail_sha256":TAIL_SHA,
            "status":"measured" if all(r["status"]=="measured" for r in rows) else "incomplete","rows":rows}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--old",required=True,type=Path);p.add_argument("--tail",required=True,type=Path)
    a=p.parse_args();report=run(a.old,a.tail);print(json.dumps(report,indent=2,allow_nan=False))
    raise SystemExit(0 if report["status"]=="measured" else 1)
