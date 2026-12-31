"""Single-instance offline per-block processing deadline observations, no DAW claim."""
import json,subprocess,sys,statistics,math
from hashlib import sha256
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_filter2_high_rate_native import CASES,selected,compile_exact
from scripts.check_len_filter2_high_rate_resampler import BASE,host_header
from scripts.check_len_filter2_high_rate_compensated import compensated_source
from scripts.check_len_filter2_phase_major import optimized
BLOCKS=(64,128,256,512)
WARM=144000
FRAMES=49152

def block_harness(factor):
    return host_header(factor)+f"""
#include <chrono>
#include <cstdint>
#include <cstdlib>
#include <vector>
uint32_t step(uint32_t& x){{x^=x<<13;x^=x>>17;x^=x<<5;return x;}}
double sample(uint32_t& x){{return (double(step(x))-2147483648.0)/68719476736.0;}}
int main(int argc,char**argv){{
 if(argc!=2)return 2;
 int block=std::atoi(argv[1]);if(block!=64&&block!=128&&block!=256&&block!=512)return 2;
 constexpr int WARM={WARM},FRAMES={FRAMES};
 std::vector<std::array<double,2>> x(WARM+FRAMES),y(FRAMES);
 std::vector<double> elapsed(FRAMES/block);
 uint32_t a=0x97F1C045u,b=0xC042F977u;
 for(auto& v:x)v={{sample(a),sample(b)}};
 Host host;
 for(int i=0;i<WARM;i++)host.process(x[i],false);
 for(int j=0;j<FRAMES/block;j++){{
  auto t=std::chrono::steady_clock::now();
  for(int q=0;q<block;q++)y[j*block+q]=host.process(x[WARM+j*block+q],false);
  auto end=std::chrono::steady_clock::now();
  elapsed[j]=std::chrono::duration<double>(end-t).count();
 }}
 for(auto d:elapsed)std::fprintf(stderr,"%.17g\\n",d);
 if(std::fwrite(y.data(),sizeof(double)*2,FRAMES,stdout)!=FRAMES)return 5;
}}
"""

def measure():
    fits=selected();rows=[]
    for mode,rate in CASES:
        factor=rate//BASE;src=compensated_source(fits,mode,rate);h=block_harness(factor)
        hashes=[];identities={}
        for name,source in (("historical",h),("phase_major",optimized(h,factor))):
            with compile_exact(src,source,rate)as(exe,identity):
                identities[name]=identity
                for block in BLOCKS:
                    p=subprocess.run([str(exe),str(block)],capture_output=True,check=True,timeout=180)
                    raw=p.stdout;elapsed=[float(v)for v in p.stderr.decode().splitlines()]
                    if len(raw)!=FRAMES*16 or len(elapsed)!=FRAMES//block or any(not math.isfinite(t)or t<0 for t in elapsed):raise ValueError("Invalid block output/timing count")
                    if not np.isfinite(np.frombuffer(raw,dtype=np.float64)).all():raise ValueError("Nonfinite output")
                    digest=sha256(raw).hexdigest();hashes.append(digest);deadline=block/BASE
                    ordered=sorted(elapsed);p95=ordered[math.ceil(len(ordered)*.95)-1]
                    rows.append({"mode":mode,"layout":name,"block_frames":block,"block_count":len(elapsed),"deadline_seconds":deadline,
                                 "median_seconds":statistics.median(elapsed),"p95_seconds":p95,"max_seconds":max(elapsed),
                                 "over_deadline_blocks":sum(v>deadline for v in elapsed),"raw_output_sha256":digest,
                                 "elapsed_seconds":elapsed})
        if len(set(hashes))!=1:raise ValueError("Block segmentation/layout changed actual raw output")
        for k in ("source_sha256","generated_cpp_sha256","generated_header_sha256"):
            if identities["historical"][k]!=identities["phase_major"][k]:raise ValueError("Compiled filter core changed")
    return {"scope":"offline_single_instance_unpaced_fixed_host_processing_block_timing","blocks":BLOCKS,"warmup_frames":WARM,
            "measurement_frames":FRAMES,"base_rate_hz":BASE,"rows":rows,"preallocated_buffers":True,
            "includes_audio_device_and_DAW":False,"paced_callback":False,"whole_circuit_DSP_qualified":False,
            "real_time_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
