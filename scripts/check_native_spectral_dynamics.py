"""Prospective native shaped stage probes and coherent sustained-tone checks."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

import numpy as np

from scripts import check_nominal_rate_fidelity as rates
from scripts import check_oversampled_host_fidelity as direct
from scripts import check_polyphase_host_fidelity as poly
from scripts import check_native_polyphase_host as native
from scripts import check_native_quantization_feedback as feedback

PRIOR_SHA = "444492c1a4688fe5d5ad2f6e956f3c0226cdf95a4e003ec8d8c05691ccc9e0df"
FREQUENCIES = (20, 1000, 10000, 20000)
AMPLITUDES = (.8, .08)
WINDOW = 4800


def prior_map(path):
    raw = Path(path).read_bytes()
    if sha256(raw).hexdigest() != PRIOR_SHA:
        raise ValueError("Expected exact checkpoint 114 report.")
    data = json.loads(raw)
    rows = {(r["family"], r["output"], r["rate"], r["mode"]): r for r in data["cases"]}
    if data["status"] != "measured" or set(rows) != set(native.SPOTS) or len(rows) != 15:
        raise ValueError("Incomplete prior population.")
    if any(r["alternatives"]["all"]["qualification"] != "qualified" for r in rows.values()):
        raise ValueError("Prior joint gate not qualified.")
    return rows


def probe_harness(factor):
    base = feedback.host_harness(factor, "all")
    if factor not in (2, 4, 8):
        raise ValueError("Isolated probe requires a resampling factor.")
    replace = feedback.replace_once
    base = replace(base, "float process(float x, bool wire) {",
                   "float process(float x, bool wire, const float* supplied=nullptr, float* captured=nullptr) {")
    base = replace(base, "float y=wire ? kernel_input : Circuit_filter_sample(ctx,kernel_input,1.f);",
                   """if(captured) captured[p]=kernel_input;
      float y=supplied ? supplied[p] : (wire ? kernel_input : Circuit_filter_sample(ctx,kernel_input,1.f));""")
    base = replace(base, "if(argc>1 && !wire && !kernel)return 2;",
                   """const bool image=argc==2 && std::strcmp(argv[1],"--image")==0;
  const bool alias=argc==2 && std::strcmp(argv[1],"--alias")==0;
  if(argc>1 && !wire && !kernel && !image && !alias)return 2;""")
    base = replace(base, "float y=kernel?Circuit_filter_sample(host.ctx,x,1.f):host.process(x,wire);",
                   """if(image){
      float captured[L]{};
      host.process(x,true,nullptr,captured);
      for(float a:captured){if(!std::isfinite(a))return 4; std::printf("%.10g\\n",a);}
      continue;
    }
    float supplied[L]{};
    if(alias){
      supplied[0]=x;
      for(int p=1;p<L;++p){
        if(std::scanf("%127s",token)!=1)return 3;
        char* stop=nullptr;
        supplied[p]=std::strtof(token,&stop);
        if(stop==token || *stop || !std::isfinite(supplied[p]))return 3;
      }
    }
    float y=alias?host.process(0.f,true,supplied):kernel?Circuit_filter_sample(host.ctx,x,1.f):host.process(x,wire);""")
    return base


def stage_render(exe, values, factor, mode):
    x = poly.finite_vector(values)
    if mode not in ("image", "alias") or factor not in (2, 4, 8):
        raise ValueError("Explicit stage and rate required.")
    if mode == "alias" and len(x) % factor:
        raise ValueError("Partial high-rate frame.")
    if len(x) > 65536:
        raise ValueError("Bounded stage input required.")
    p = subprocess.run([str(exe), "--"+mode],
                       input="\n".join(format(v, ".17g") for v in x)+"\n",
                       text=True, capture_output=True, timeout=30)
    if p.returncode:
        raise ValueError("Native stage exit " + str(p.returncode))
    out = np.asarray([float(v) for v in p.stdout.splitlines()])
    count = len(x)*factor if mode == "image" else len(x)//factor
    if len(out) != count or not np.isfinite(out).all():
        raise ValueError("Missing/nonfinite stage output.")
    return out


def stage_check(case, factor):
    rate = factor*direct.BASE_RATE
    src = feedback.shaped_source(case, "C", rate, "ordinary", "all")
    impulse = np.zeros(direct.IMPULSE_SAMPLES); impulse[0] = 1.
    stimulus = direct.series_nonimpulse_stimulus()
    with feedback.factory("all")(src, rate) as (original, _):
        baseline = native.native_render(original, stimulus)
        expected_wire = native.native_render(original, impulse, wire=True)
    with native.native_executable(src, rate, harness=probe_harness(factor)) as (exe, identity):
        ordinary = native.native_render(exe, stimulus)
        wire = native.native_render(exe, impulse, wire=True)
        control = (np.array_equal(ordinary, baseline) and np.array_equal(wire, expected_wire)
                   and np.array_equal(native.native_render(exe, stimulus, direct.partition(len(stimulus))), ordinary)
                   and np.array_equal(native.native_render(exe, stimulus), ordinary))
        images, aliases = [], []
        n = np.arange(direct.TONE_SAMPLES+direct.SETTLE_SAMPLES)
        for f in (1000, 10000, 20000):
            x = np.cos(2*np.pi*f*n/direct.BASE_RATE)
            y = stage_render(exe, x, factor, "image")
            ref = poly.interpolate(x, factor)
            y_window = y[-direct.TONE_SAMPLES*factor:]
            fundamental = direct.band_amplitude(y_window, f, rate)
            if fundamental <= 0:
                raise ValueError("Zero interpolation fundamental.")
            for k in range(1, factor+1):
                for image in (k*direct.BASE_RATE-f, k*direct.BASE_RATE+f):
                    if 28000 <= image < rate/2:
                        db = direct.db(direct.band_amplitude(y_window, image, rate)/fundamental)
                        images.append({"input_hz": f, "image_hz": image, "relative_db": db,
                                       "passed": db <= direct.IMAGE_DB, "native_sha256": direct.trace_hash(y),
                                       "reference_sha256": direct.trace_hash(ref), "peak_error": poly.peak(y,ref)})
        n = np.arange((direct.TONE_SAMPLES+direct.SETTLE_SAMPLES)*factor)
        for f in (28000,35000,47000,76000,95000):
            if f >= rate/2: continue
            x = np.cos(2*np.pi*f*n/rate)
            y = stage_render(exe,x,factor,"alias")
            ref=poly.decimate(x,factor)
            folded=abs((f+direct.BASE_RATE/2)%direct.BASE_RATE-direct.BASE_RATE/2)
            db=direct.db(direct.band_amplitude(y[-direct.TONE_SAMPLES:],folded,direct.BASE_RATE))
            aliases.append({"internal_hz":f,"folded_hz":folded,"relative_db":db,
                            "passed":db<=direct.IMAGE_DB,"native_sha256":direct.trace_hash(y),
                            "reference_sha256":direct.trace_hash(ref),"peak_error":poly.peak(y,ref)})
    band=np.linspace(20.,20000.,1025)
    errors=direct.errors(direct.dtft(wire,band,direct.BASE_RATE)*direct.alignment(band,factor),
                         np.ones(len(band),complex))
    peak=int(np.argmax(abs(wire)))
    stop=-direct.db(np.max(abs(direct.dtft(direct.taps(factor),np.linspace(28000.,rate/2,1025),rate))))
    wire_ok=peak==direct.DELAY and errors["max_gain_db"]<=direct.WIRE_GAIN_DB and errors["max_phase_deg"]<=direct.WIRE_PHASE_DEG
    passed=control and wire_ok and stop>=direct.STOP_DB and all(r["passed"] for r in images+aliases)
    return {"factor":factor,"status":"measured" if control else "incomplete",
            "qualified":bool(passed),"ordinary_control":bool(control),"identity":identity,
            "wire_peak":peak,"wire_errors":errors,"wire_sha256":direct.trace_hash(wire),
            "wire_ok":bool(wire_ok),"analytic_stop_db":stop,"images":images,"aliases":aliases}


def stimulus(amplitude):
    n=np.arange(2*WINDOW)
    return amplitude/len(FREQUENCIES)*sum(np.cos(2*np.pi*f*n/direct.BASE_RATE) for f in FREQUENCIES)


def coherent(y):
    return direct.dtft(y[-WINDOW:],np.asarray(FREQUENCIES),direct.BASE_RATE)*(2./WINDOW)


def sustained(case, output, rate, mode, prior):
    src=feedback.shaped_source(case,output,rate,mode,"all")
    ref_src=rates.diagnostic_source(case,output,rate,mode)
    factor=rate//direct.BASE_RATE
    impulse=np.zeros(direct.IMPULSE_SAMPLES);impulse[0]=1.
    values=direct.series_nonimpulse_stimulus()
    run=[]
    with feedback.factory("all")(src,rate) as (exe,identity):
        matches=identity==prior["identity"]
        for key,x in (("impulse",impulse),("nonimpulse",values)):
            actual=native.native_render(exe,x)
            js,_=native.js_render(ref_src,x,factor)
            matches &= direct.trace_hash(actual)==prior[key]["native_sha256"] and direct.trace_hash(js)==prior[key]["original_js_sha256"]
        for amplitude in AMPLITUDES:
            x=stimulus(amplitude)
            js,js_hash=native.js_render(ref_src,x,factor)
            y=native.native_render(exe,x)
            blocks=direct.partition(len(x))
            partition=native.native_render(exe,x,blocks)
            fresh=native.native_render(exe,x)
            negative=native.native_render(exe,x,blocks,reset=True)
            delta=y-js
            expected=coherent(js); actual=coherent(y)
            if np.min(abs(expected))<=1e-12 or np.min(abs(actual))<=1e-12:
                raise ValueError("Insufficient nonzero coherent transfer.")
            error=direct.errors(actual,expected)
            peak=float(np.max(abs(delta)))
            partition_ok=np.array_equal(y,partition) and np.array_equal(y,fresh)
            reset_diff=poly.peak(y,negative)
            run.append({"amplitude":amplitude,"status":"measured","qualified":bool(matches and partition_ok and reset_diff>1e-6 and peak<=native.NATIVE_WAVEFORM_V and error["max_gain_db"]<=.001 and error["max_phase_deg"]<=.01),
                        "partition_equal":bool(partition_ok),"reset_negative_peak":reset_diff,
                        "waveform_peak":peak, "window_residual_rms":float(np.sqrt(np.mean(delta[-WINDOW:]**2))),
                        "frequency_error":error,"stimulus_sha256":direct.trace_hash(x),
                        "native_sha256":direct.trace_hash(y),"js_sha256":direct.trace_hash(js),"js_compiler_sha256":js_hash})
    return {"status":"measured" if matches else "incomplete","baseline_matches":bool(matches),
            "identity":identity,"attempts":run}


def run(prior):
    nominal={c.family:c for c in rates.population() if c.draw==0}
    stage=[]; cases=[]
    for factor in (2,4,8):
        try: stage.append(stage_check(nominal["rc"],factor))
        except (ValueError,RuntimeError,OSError,subprocess.SubprocessError) as e:
            stage.append({"factor":factor,"status":"blocked","reason":str(e)})
    for name,out,rate,mode in native.SPOTS:
        row={"family":name,"output":out,"rate":rate,"mode":mode}
        try: row.update(sustained(nominal[name],out,rate,mode,prior[name,out,rate,mode]["alternatives"]["all"]))
        except (ValueError,RuntimeError,OSError,subprocess.SubprocessError) as e:
            row.update(status="blocked",reason=str(e))
        cases.append(row)
    complete=all(x["status"]=="measured" for x in stage+cases)
    complete &= sum(len(x.get("images",[])) for x in stage)==33 and sum(len(x.get("aliases",[])) for x in stage)==13
    complete &= sum(len(x.get("attempts",[])) for x in cases)==30
    return {"scope":"native diagnostic spectral and sustained; no product admission",
            "status":"measured" if complete else "incomplete","prior_sha256":PRIOR_SHA,
            "stage":stage,"cases":cases}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--prior",required=True)
    d=run(prior_map(p.parse_args().prior)); print(json.dumps(d,indent=2,allow_nan=False))
    raise SystemExit(0 if d["status"]=="measured" else 1)


if __name__=="__main__":
    main()
