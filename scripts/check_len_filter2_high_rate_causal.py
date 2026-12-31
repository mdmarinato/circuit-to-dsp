"""Actual 48 kHz causal high-factor native Filter2 diagnostic, selected modes.

Run the exact CP428 delta numerator kernels behind CP429 real FIR, with
full fixed 3 s warm-up and 0.1 s coherent scoring. Independent actual nominal
translated AC reference. Separate absolute and wire-relative comparisons.
Not a real-time CPU, general mode/control, original model or physical claim.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_filter2_high_rate_native import (CASES, FRACTION, Q, TONES, AMPS, PHASES,
    SETTLE_SECONDS, WINDOW_SECONDS, selected, source, compile_exact)
from scripts.check_len_filter2_high_rate_resampler import BASE, FACTORS, DELAY, host_header
from scripts.check_len_filter2_joint_finite import finite_deck
from scripts.check_len_filter2_switch import measure as switch_review
from scripts.check_len_adder_signal_reference import model_bytes,TL074_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.spice_decks import ac_responses
from scripts.check_len_filter2_direct_causal import verdict

NATIVE_SHA="f171cb4eba3ce920af9ce0f6a0afea457bb14f9b49a17e25d09a7bf52a96c0db"
WIRE_SHA="50606d69d556cf0c41d8f4b96918c4142777d98d2af49b4805b4bf3417d749de"
SETTLE=BASE*SETTLE_SECONDS
WINDOW=int(BASE*WINDOW_SECONDS)
HOLDOUT_TONES=((40,19870),(90,17990))
FRESH_COMP_TONES=((30,19990),(100,18970))


def harness(factor,tones=TONES):
    if factor not in FACTORS or tones not in (TONES,HOLDOUT_TONES,FRESH_COMP_TONES):raise ValueError("Unreviewed factor or test tones.")
    freqs=tuple(f for fs in tones for f in fs)
    return host_header(factor)+f"""
constexpr int RATE={BASE},SETTLE={SETTLE},WINDOW={WINDOW};
constexpr double PI=3.14159265358979323846,F[4]={{{','.join(map(str,freqs))}}};
constexpr double A[2]={{{','.join(map(str,AMPS))}}},P[2]={{{','.join(map(str,PHASES))}}};
int main(int argc,char**argv){{
 bool wire=argc==2 && std::strcmp(argv[1],"--wire")==0;
 if(argc>1 && !wire)return 2;
 Host host;
 double re[4][4]={{}},im[4][4]={{}},peak[2]={{}};
 for(int i=0;i<SETTLE+WINDOW;i++){{
  double theta[4];for(int k=0;k<4;k++)theta[k]=2*PI*F[k]*i/RATE;
  double x1=A[0]*std::sin(theta[0]+P[0])+A[1]*std::sin(theta[1]+P[1]);
  double x2=A[0]*std::sin(theta[2]+P[0])+A[1]*std::sin(theta[3]+P[1]);
  auto y=host.process({{x1,x2}},wire);
  if(!std::isfinite(y[0])||!std::isfinite(y[1]))return 5;
  if(i>=SETTLE){{
   double v[4]={{x1,x2,y[0],y[1]}};
   for(int j=0;j<2;j++)peak[j]=std::max(peak[j],std::abs(v[j+2]));
   for(int k=0;k<4;k++)for(int j=0;j<4;j++){{
    re[k][j]+=std::cos(theta[k])*v[j];im[k][j]-=std::sin(theta[k])*v[j];
   }}
  }}
 }}
 for(int k=0;k<4;k++)for(int j=0;j<4;j++)std::printf("%.17g %.17g\\n",re[k][j]/WINDOW,im[k][j]/WINDOW);
 std::printf("%.17g %.17g\\n",peak[0],peak[1]);
}}
"""


def parse(raw):
    parsed=np.asarray([[float(x) for x in line.split()] for line in raw.decode().splitlines()])
    if parsed.shape!=(17,2) or not np.isfinite(parsed).all():raise ValueError("Incomplete spectral observation.")
    return (parsed[:16,0]+1j*parsed[:16,1]).reshape(4,4),parsed[-1].tolist()


def measure(directory,model_path,*,tones=TONES):
    if tones not in (TONES,HOLDOUT_TONES):raise ValueError("Unreviewed test tones.")
    def verified(name,sha):
        raw=(ROOT/"database/source-revision-audits"/name).read_bytes()
        if sha256(raw).hexdigest()!=sha:raise ValueError("Exact prior execution receipt differs.")
        return json.loads(raw)
    prior=verified("len-filter2-high-rate-native-428.json",NATIVE_SHA)
    wires=verified("len-filter2-high-rate-resampler-429.json",WIRE_SHA)
    switch_review(directory); model=translate_linear_poly(model_bytes(model_path,TL074_SHA))
    sections=selected();freqs=tuple(f for fs in tones for f in fs);sorted_freq=sorted(freqs)
    refs=ac_responses({f"{mode}-{d}":finite_deck(model,(True,True),d,
              ((mode,FRACTION,Q,.25),(mode,FRACTION,Q,.25)),1000,100000,12)
              for mode,_ in CASES for d in (0,1)},sorted_freq,probes=("out1","out2"))
    rows=[];hosts=[]
    for mode,rate in CASES:
        factor=rate//BASE
        src=source(sections,mode,rate)
        if sha256(src.encode()).hexdigest()!=next(v["identity"]["source_sha256"] for v in prior["hosts"] if v["mode"]==mode):
            raise ValueError("Exact prior kernel differs.")
        wctrl=next(v for v in wires["rows"] if v["factor"]==factor)
        if wctrl["wire_delay_samples"]!=DELAY or wctrl["peak_reference_error"]>1e-12:raise ValueError("Wire gate differs.")
        with compile_exact(src,harness(factor,tones),rate) as (exe,identity):
            raw=subprocess.check_output([str(exe)],timeout=240)
            wire_raw=subprocess.check_output([str(exe),"--wire"],timeout=240)
            repeat=subprocess.check_output([str(exe)],timeout=240)
            if raw!=repeat:raise ValueError("Exact native reset differs.")
        vals,peaks=parse(raw);wire,_=parse(wire_raw)
        hosts.append({"mode":mode,"rate_hz":rate,"factor":factor,"identity":identity,"repeat_exact":True,
                      "observations_sha256":sha256(raw).hexdigest(),"wire_observations_sha256":sha256(wire_raw).hexdigest(),
                      "peak_v":peaks,"wire_impulse_trace_sha256":wctrl["wire_trace_sha256"]})
        for k,f in enumerate(freqs):
            d=k//2;a=vals[k,d];wa=wire[k,d]
            if abs(a)<.007 or abs(vals[k,1-d])>1e-12 or abs(wa-a)>1e-14 or abs(wire[k,d+2])<.007:
                raise ValueError("Independent coherent input/wire control differs.")
            ref=np.asarray(refs[f"{mode}-{d}"])[sorted_freq.index(f)]
            wire_ratio=wire[k,d+2]/a
            for j in range(2):
                absolute=vals[k,j+2]/a*np.exp(2j*np.pi*f*DELAY/BASE)
                relative=vals[k,j+2]/a/wire_ratio
                rows.append({"mode":mode,"factor":factor,"driver":d+1,"output":j+1,"hz":f,"active":d==j,
                             "absolute":verdict(absolute,ref[j],d==j),
                             "wire_relative":verdict(relative,ref[j],d==j)})
    return {"scope":"actual_causal_high_factor_native_selected_Filter2_delta_signal_only",
            "direct_native_sha256":NATIVE_SHA,"wire_receipt_sha256":WIRE_SHA,
            "base_rate_hz":BASE,"latency_samples":DELAY,"tones_hz":tones,"settle_samples":SETTLE,
            "window_samples":WINDOW,"frequency_resistance_fraction":FRACTION,"Q_resistance_fraction":Q,
            "hosts":hosts,"observations":rows,"real_time_qualified":False,"whole_circuit_DSP_qualified":False,
            "physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--directory",type=Path,required=True);p.add_argument("--tl074",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.tl074),sort_keys=True,separators=(",",":"),allow_nan=False))
