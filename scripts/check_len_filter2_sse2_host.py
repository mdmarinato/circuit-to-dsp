"""Separate x86 SSE2 lane-pair FIR diagnostic, exact ordered double arithmetic."""
import json,subprocess,sys
from pathlib import Path
from hashlib import sha256
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_filter2_interleaved_host import interleaved_header
from scripts.check_len_filter2_high_rate_resampler import BASE,host_header
from scripts.check_len_filter2_high_rate_native import CASES,selected,compile_exact
from scripts.check_len_filter2_high_rate_compensated import compensated_source
from scripts.check_len_filter2_phase_major_raw import raw_harness,read
from scripts.check_len_filter2_high_rate_causal import harness,FRESH_COMP_TONES
PRIOR_SHA="46629cf3ed92bc197656d645cff59991a622c67f69b4bb6a71f31fb913a423cf"

def sse2_header(factor):
    old=interleaved_header(factor)
    prior_in="double in[2]={};\n   for(int q=0;q<64+(p==0);++q)\n    for(int j=0;j<2;j++)in[j]+=interp[p][q]*xhist[xi+q][j];"
    new_in="""double in[2]={};
   __m128d acc=_mm_setzero_pd();
   for(int q=0;q<64+(p==0);++q)
    acc=_mm_add_pd(acc,_mm_mul_pd(_mm_set1_pd(interp[p][q]),_mm_loadu_pd(xhist[xi+q].data())));
   _mm_storeu_pd(in,acc);"""
    prior_out="if(p==0)for(int k=0;k<H;k++)for(int j=0;j<2;j++)out[j]+=taps[k]*yhist[yi+k][j];"
    new_out="""if(p==0){
    __m128d acc=_mm_setzero_pd();
    for(int k=0;k<H;k++)
     acc=_mm_add_pd(acc,_mm_mul_pd(_mm_set1_pd(taps[k]),_mm_loadu_pd(yhist[yi+k].data())));
    _mm_storeu_pd(out.data(),acc);
   }"""
    if old.count(prior_in)!=1 or old.count(prior_out)!=1:raise ValueError("Exact prior interleaved loop differs")
    return "#include <emmintrin.h>\n#if !defined(__SSE2__)\n#error Experimental SSE2 host requires SSE2\n#endif\n"+old.replace(prior_in,new_in,1).replace(prior_out,new_out,1)

def sse2(h,factor):
    old=host_header(factor)
    if not h.startswith(old):raise ValueError("Unexpected historical prefix")
    return sse2_header(factor)+h[len(old):]

def measure():
    raw=(ROOT/"database/source-revision-audits/len-filter2-interleaved-host-611.json").read_bytes()
    if sha256(raw).hexdigest()!=PRIOR_SHA:raise ValueError("Prior exact interleaved receipt differs")
    prior=json.loads(raw);fits=selected();rows=[]
    for mode,rate in CASES:
        factor=rate//BASE;src=compensated_source(fits,mode,rate);exp=next(v for v in prior["rows"]if v["mode"]==mode)
        with compile_exact(src,sse2(raw_harness(factor),factor),rate)as(exe,identity):
            signal=subprocess.check_output([str(exe)],timeout=90);wire=subprocess.check_output([str(exe),"--wire"],timeout=90)
        read(signal);read(wire)
        with compile_exact(src,sse2(harness(factor,FRESH_COMP_TONES),factor),rate)as(exe,si):
            a=subprocess.check_output([str(exe)],timeout=240);b=subprocess.check_output([str(exe),"--wire"],timeout=240)
        actual=(sha256(signal).hexdigest(),sha256(wire).hexdigest(),sha256(a).hexdigest(),sha256(b).hexdigest())
        expected=tuple(exp[k]for k in ("signal_sha256","wire_sha256","observations_sha256","wire_observations_sha256"))
        if actual!=expected:raise ValueError("SSE2 exact raw or spectral replay differs")
        for i in (identity,si):
            for key in ("source_sha256","generated_cpp_sha256","generated_header_sha256"):
                if i[key]!=exp["raw_identity"][key]:raise ValueError("Core changed")
        rows.append({"mode":mode,"factor":factor,"raw_identity":identity,"spectral_identity":si,
                     "signal_sha256":actual[0],"wire_sha256":actual[1],"observations_sha256":actual[2],"wire_observations_sha256":actual[3],
                     "raw_scalar_bit_comparisons":len(signal)//8+len(wire)//8})
    return {"scope":"experimental_SSE2_two_lane_exact_ordered_FIR_replay","prior_interleaved_sha256":PRIOR_SHA,"rows":rows,
            "raw_scalar_bit_comparisons":sum(v["raw_scalar_bit_comparisons"]for v in rows),"performance_measured":False,
            "portable_architecture_qualified":False,"real_time_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
