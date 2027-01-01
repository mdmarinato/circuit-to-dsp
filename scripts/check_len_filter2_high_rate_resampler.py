"""New actual high-factor causal FIR diagnostic for selected Filter2 modes.

Uses the existing Kaiser sinc formula at explicitly higher integer factors;
does not widen the production converter or existing 1/2/4/8 study. Wire
impulse control compares actual compiled sequential FIR to independent direct
convolution. This module's diagnostic is not real-time/product qualification.
"""
from hashlib import sha256
import gzip
import json
from pathlib import Path
import subprocess
import sys
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_oversampled_host_fidelity import BETA,DELAY
from scripts.check_len_filter2_high_rate_native import CASES, selected, source, compile_exact

BASE=48000
FACTORS=(32,64,128)
WIRE_FRAMES=160


TAP_ARCHIVE=ROOT/"database/source-revision-audits/len-filter2-high-rate-taps-archive-798.json"
TAP_ARCHIVE_SHA="2d87a355c09277e9e696efa24264e847628323b4df0d50473fd8f9403b18b96e"
WIRE_RECEIPT_SHA="50606d69d556cf0c41d8f4b96918c4142777d98d2af49b4805b4bf3417d749de"


def design_taps(factor):
    if factor not in FACTORS:raise ValueError("Unreviewed experimental factor.")
    n=np.arange(-32*factor,32*factor+1)
    h=np.sinc(n/factor)*np.kaiser(len(n),BETA)/factor
    return h/np.sum(h)


def taps(factor):
    """Use the exact historical compiled coefficients, not platform libm output."""
    if factor not in FACTORS:raise ValueError("Unreviewed experimental factor.")
    raw=TAP_ARCHIVE.read_bytes()
    if sha256(raw).hexdigest()!=TAP_ARCHIVE_SHA:raise ValueError("Frozen FIR ledger differs.")
    ledger=json.loads(raw)
    prior=(ROOT/"database/source-revision-audits/len-filter2-high-rate-resampler-429.json").read_bytes()
    if sha256(prior).hexdigest()!=WIRE_RECEIPT_SHA or ledger["prior_wire_receipt_sha256"]!=WIRE_RECEIPT_SHA:
        raise ValueError("Original compiled wire receipt differs.")
    path=ROOT/ledger["full_receipt_path"];packed=path.read_bytes()
    if sha256(packed).hexdigest()!=ledger["full_receipt_gzip_sha256"]:
        raise ValueError("Frozen FIR compressed bytes differ.")
    data=gzip.decompress(packed)
    if sha256(data).hexdigest()!=ledger["full_receipt_uncompressed_sha256"]:
        raise ValueError("Frozen FIR raw bytes differ.")
    previous={v["factor"]:v for v in json.loads(prior)["rows"]}
    offset=0;selected=None
    if [v["factor"]for v in ledger["rows"]]!=list(FACTORS):raise ValueError("Frozen FIR profile population differs.")
    for v in ledger["rows"]:
        n=v["count"]
        if n!=64*v["factor"]+1 or v["byte_offset"]!=offset:raise ValueError("Frozen FIR layout differs.")
        b=data[offset:offset+8*n];offset+=8*n
        if sha256(b).hexdigest()!=v["tap_sha256"] or v["tap_sha256"]!=previous[v["factor"]]["tap_sha256"]:
            raise ValueError("Frozen FIR profile identity differs.")
        h=np.frombuffer(b,dtype="<f8").copy()
        if not np.isfinite(h).all():raise ValueError("Invalid frozen FIR taps.")
        if v["factor"]==factor:selected=h
    if selected is None or offset!=len(data):raise ValueError("Frozen FIR archive is incomplete.")
    return selected


def host_header(factor):
    h=taps(factor)
    coeff=",".join(format(v,".17g") for v in h)
    # Contiguous duplicated circular arrays retain newest-to-oldest order;
    # no state truncation or stage-dependent phase search.
    return f"""#include <array>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <algorithm>
#include <limits>
#include "circuit.h"
static_assert(std::numeric_limits<float>::is_iec559 && std::numeric_limits<float>::digits==24);
constexpr int L={factor},H={len(h)};
constexpr double taps[H]={{{coeff}}};
struct Host{{
 Circuit_route_type ctx;
 std::array<std::array<double,130>,2> xhist{{}};
 std::array<std::array<double,2*H>,2> yhist{{}};
 int xi=0,yi=0;
 Host(){{Circuit_route_init(ctx);}}
 std::array<double,2> process(const std::array<double,2>& x,bool wire){{
  xi=(xi+64)%65;
  for(int j=0;j<2;j++) xhist[j][xi]=xhist[j][xi+65]=x[j];
  std::array<double,2> out{{}};
  for(int p=0;p<L;p++){{
   double in[2]={{}};
   for(int k=p,q=0;k<H;k+=L,++q)
    for(int j=0;j<2;j++)in[j]+=L*taps[k]*xhist[j][xi+q];
   double y[2];
   if(wire){{y[0]=in[0];y[1]=in[1];}}
   else{{Circuit_route(ctx,float(in[0]),float(in[1]));y[0]=Circuit_route_ret_0(ctx);y[1]=Circuit_route_ret_1(ctx);}}
   yi=(yi+H-1)%H;
   for(int j=0;j<2;j++)yhist[j][yi]=yhist[j][yi+H]=y[j];
   if(p==0)for(int k=0;k<H;k++)for(int j=0;j<2;j++)out[j]+=taps[k]*yhist[j][yi+k];
  }}
  return out;
 }}
}};
"""


def wire_harness(factor):
    return host_header(factor)+f"""
int main(){{
 Host host;
 for(int i=0;i<{WIRE_FRAMES};i++){{
  auto y=host.process({{i==0?1.:0.,0.}},true);
  std::printf("%.17g %.17g\\n",y[0],y[1]);
 }}
}}
"""


def wire_reference(factor):
    kernel=taps(factor)
    # Causal impulse: interpolation response L*h, decimator h, exact
    # phase-0 selection. Independent direct convolution in float64.
    response=np.convolve(factor*kernel,kernel)
    out=np.zeros(WIRE_FRAMES)
    samples=response[::factor]
    out[:len(samples)]=samples
    return out


def measure():
    fits=selected();rows=[]
    for mode,rate in CASES:
        factor=rate//BASE
        host=wire_harness(factor)
        with compile_exact(source(fits,mode,rate),host,rate) as (exe,identity):
            raw=subprocess.check_output([str(exe)],timeout=90)
            repeat=subprocess.check_output([str(exe)],timeout=90)
        y=np.array([[float(x) for x in line.split()] for line in raw.decode().splitlines()])
        if y.shape!=(WIRE_FRAMES,2) or raw!=repeat or not np.isfinite(y).all():raise ValueError("Actual wire output differs.")
        target=wire_reference(factor)
        peak=float(np.max(abs(y[:,0]-target)))
        if np.argmax(abs(y[:,0]))!=DELAY or np.any(y[:,1]!=0) or peak>1e-12:
            raise ValueError("Exact wire phase/delay or direct reference gate failed.")
        rows.append({"factor":factor,"rate_hz":rate,"identity":identity,"wire_trace_sha256":sha256(raw).hexdigest(),
                     "wire_delay_samples":int(np.argmax(abs(y[:,0]))),"peak_reference_error":peak,
                     "cross_lane_peak":float(np.max(abs(y[:,1]))),"repeat_exact":True,
                     "tap_sha256":sha256(taps(factor).astype("<f8").tobytes()).hexdigest()})
    return {"scope":"actual_compiled_high_factor_causal_FIR_wire_only","base_rate_hz":BASE,
            "wire_frames":WIRE_FRAMES,"latency_samples":DELAY,"rows":rows,
            "model_signal_qualified":False,"real_time_qualified":False,"whole_circuit_DSP_qualified":False,
            "physical_fidelity":"not_run"}


if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
