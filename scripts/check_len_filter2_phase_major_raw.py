"""Exact raw sample bits of historical and phase-major fixed Filter2 hosts."""
import argparse,json,subprocess,sys
from hashlib import sha256
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_filter2_high_rate_resampler import host_header,BASE
from scripts.check_len_filter2_high_rate_native import CASES,selected,compile_exact
from scripts.check_len_filter2_high_rate_compensated import compensated_source
from scripts.check_len_filter2_phase_major import optimized
FRAMES=4096
PASSES=2

def raw_harness(factor):
    return host_header(factor)+f"""
#include <cstdint>
uint32_t step(uint32_t& x){{x^=x<<13;x^=x>>17;x^=x<<5;return x;}}
double sample(uint32_t& x){{return (double(step(x))-2147483648.0)/68719476736.0;}}
int main(int argc,char**argv){{
 bool wire=argc==2 && std::strcmp(argv[1],"--wire")==0;
 if(argc>1 && !wire)return 2;
 for(int r=0;r<{PASSES};++r){{
  Host host;
  uint32_t sa=0x17E9A22Bu,sb=0xB94732C1u;
  for(int i=0;i<{FRAMES};++i){{
   std::array<double,2> x{{}};
   if(i==0)x[0]=0.03125;
   else if(i<1024)x[0]=sample(sa);
   else if(i==1024)x[1]=-0.03125;
   else if(i<2048)x[1]=sample(sb);
   else if(i<3072){{x[0]=sample(sa);x[1]=sample(sb);}}
   else if(i<3584){{x[0]=0.015625;x[1]=(i%2)?0.015625:-0.015625;}}
   auto y=host.process(x,wire);
   if(!std::isfinite(y[0])||!std::isfinite(y[1]))return 5;
   if(std::fwrite(y.data(),sizeof(double),2,stdout)!=2)return 6;
  }}
 }}
}}
"""

def read(raw):
    size=FRAMES*2*8
    if len(raw)!=size*PASSES or raw[:size]!=raw[size:]:raise ValueError("Raw reset bytes or output count differs")
    values=np.frombuffer(raw,dtype=np.float64).reshape(PASSES,FRAMES,2)
    if not np.isfinite(values).all():raise ValueError("Nonfinite raw output")
    return values

def measure():
    fits=selected();rows=[]
    for mode,rate in CASES:
        factor=rate//BASE;src=compensated_source(fits,mode,rate);h=raw_harness(factor)
        outputs={}
        for name,host in (("historical",h),("phase_major",optimized(h,factor))):
            with compile_exact(src,host,rate)as(exe,identity):
                signal=subprocess.check_output([str(exe)],timeout=90)
                wire=subprocess.check_output([str(exe),"--wire"],timeout=90)
            s=read(signal);w=read(wire)
            # First interval drives left only; independent right-lane is exactly absent.
            if np.any(s[:,:1024,1]!=0)or np.any(w[:,:1024,1]!=0):raise ValueError("Absent lane not zero")
            outputs[name]=(identity,signal,wire)
        a,b=outputs.values()
        if a[1:]!=b[1:]:raise ValueError("Historical and phase-major sample bits differ")
        for k in ("source_sha256","generated_cpp_sha256","generated_header_sha256"):
            if a[0][k]!=b[0][k]:raise ValueError("Core compilation differs")
        rows.append({"mode":mode,"factor":factor,"historical_identity":a[0],"phase_major_identity":b[0],
                     "signal_sha256":sha256(a[1]).hexdigest(),"wire_sha256":sha256(a[2]).hexdigest(),
                     "signal_scalars":len(a[1])//8,"wire_scalars":len(a[2])//8,"reset_repeat_exact":True,"absent_lane_exact":True})
    return {"scope":"exact_raw_double_bit_replay_historical_vs_phase_major_fixed_Filter2",
            "frames_per_pass":FRAMES,"passes_per_host":PASSES,"rows":rows,
            "scalar_bit_comparisons":sum(v["signal_scalars"]+v["wire_scalars"]for v in rows),
            "real_time_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
