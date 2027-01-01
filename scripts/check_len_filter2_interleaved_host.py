"""Phase-major Filter2 with contiguous two-lane history, exact raw replay."""
import json,subprocess,sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_filter2_high_rate_resampler import BASE,host_header
from scripts.check_len_filter2_high_rate_native import CASES,selected,compile_exact
from scripts.check_len_filter2_high_rate_compensated import compensated_source
from scripts.check_len_filter2_phase_major import optimized_header
from scripts.check_len_filter2_phase_major_raw import raw_harness,read
from scripts.check_len_filter2_high_rate_causal import harness,FRESH_COMP_TONES
RAW_SHA="dc3a82efe806f1f78704284a1f39e37ffd0399f8e84cbadb8c1a68659c043131"
SPECTRAL_SHA="7189c43a125be706d66f80b32486e18f6d4b96470e02187ea300fd2db1ee1f94"

def interleaved_header(factor):
    old=optimized_header(factor)
    replacements=(
        ("std::array<std::array<double,130>,2> xhist","std::array<std::array<double,2>,130> xhist"),
        ("std::array<std::array<double,2*H>,2> yhist","std::array<std::array<double,2>,2*H> yhist"),
        ("xhist[j][xi]=xhist[j][xi+65]","xhist[xi][j]=xhist[xi+65][j]"),
        ("xhist[j][xi+q]","xhist[xi+q][j]"),
        ("yhist[j][yi]=yhist[j][yi+H]","yhist[yi][j]=yhist[yi+H][j]"),
        ("yhist[j][yi+k]","yhist[yi+k][j]"))
    for a,b in replacements:
        if old.count(a)!=1:raise ValueError("Exact prior history layout changed")
        old=old.replace(a,b,1)
    return old

def interleaved(h,factor):
    old=host_header(factor)
    if not h.startswith(old):raise ValueError("Unexpected historical prefix")
    return interleaved_header(factor)+h[len(old):]

def receipt(name,digest):
    data=(ROOT/"database/source-revision-audits"/name).read_bytes()
    if sha256(data).hexdigest()!=digest:raise ValueError("Prior receipt changed")
    return json.loads(data)

def measure():
    raw_prior=receipt("len-filter2-phase-major-raw-607.json",RAW_SHA)
    spectral_prior=receipt("len-filter2-phase-major-606.json",SPECTRAL_SHA)
    fits=selected();rows=[]
    for mode,rate in CASES:
        factor=rate//BASE;src=compensated_source(fits,mode,rate)
        exp=next(v for v in raw_prior["rows"]if v["mode"]==mode);sp=next(v for v in spectral_prior["rows"]if v["mode"]==mode)
        with compile_exact(src,interleaved(raw_harness(factor),factor),rate)as(exe,identity):
            signal=subprocess.check_output([str(exe)],timeout=90)
            wire=subprocess.check_output([str(exe),"--wire"],timeout=90)
        read(signal);read(wire)
        if sha256(signal).hexdigest()!=exp["signal_sha256"]or sha256(wire).hexdigest()!=exp["wire_sha256"]:raise ValueError("Interleaved raw bits differ")
        with compile_exact(src,interleaved(harness(factor,FRESH_COMP_TONES),factor),rate)as(exe,si):
            a=subprocess.check_output([str(exe)],timeout=240)
            b=subprocess.check_output([str(exe),"--wire"],timeout=240)
        if sha256(a).hexdigest()!=sp["observations_sha256"]or sha256(b).hexdigest()!=sp["wire_observations_sha256"]:raise ValueError("Interleaved spectral output differs")
        for i in (identity,si):
            for k in ("source_sha256","generated_cpp_sha256","generated_header_sha256"):
                if i[k]!=exp["phase_major_identity"][k]:raise ValueError("Core compilation differs")
        rows.append({"mode":mode,"factor":factor,"raw_identity":identity,"spectral_identity":si,
                     "signal_sha256":sha256(signal).hexdigest(),"wire_sha256":sha256(wire).hexdigest(),
                     "observations_sha256":sha256(a).hexdigest(),"wire_observations_sha256":sha256(b).hexdigest(),
                     "raw_scalar_bit_comparisons":len(signal)//8+len(wire)//8})
    return {"scope":"exact_phase_major_interleaved_two_lane_history_layout_diagnostic","prior_raw_sha256":RAW_SHA,
            "prior_spectral_sha256":SPECTRAL_SHA,"rows":rows,"scalar_bit_comparisons":sum(v["raw_scalar_bit_comparisons"]for v in rows),
            "performance_measured":False,"real_time_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
