"""Compile a diagnostic four-edge kernel and compare RC/threshold decisions."""
import itertools
import json
import subprocess
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from scipy.signal import lfilter
ROOT=Path(__file__).resolve().parents[1]
RATE=48000
FRAMES=2048
THRESHOLD=12/101
EPS=1e-12
LIMIT=1e-10
SOURCE=r'''
#include <cmath>
#include <iomanip>
#include <iostream>
int main(){
 double rs, sr; int normal,n;
 if(!(std::cin>>rs>>sr>>normal>>n)) return 2;
 double r=100000., c=1e-8, dt=1./sr, f[2]={0,0}, last[2]={0,0};
 double total=r+(normal?2.:1.)*rs, tau=total*c;
 double k=-std::expm1(-dt/tau);
 std::cout<<std::setprecision(17);
 for(int i=0;i<n;i++){
   double x[2]; if(!(std::cin>>x[0]>>x[1])) return 3;
   if(normal)x[1]=x[0];
   double z[2]={0,0}; int out[4];
   for(int j=0;j<2;j++){
     if(i){double slope=(x[j]-last[j])/dt; f[j]=(1-k)*f[j]+k*last[j]+slope*(dt-tau*k);}
     z[j]=(x[j]-f[j])*r/total; last[j]=x[j];
     double pr=z[j]-12./101., pf=-z[j]-12./101.;
     out[2*j]=std::abs(pr)<=1e-12?-1:(pr>0);
     out[2*j+1]=std::abs(pf)<=1e-12?-1:(pf>0);
   }
   std::cout<<z[0]<<" "<<z[1]<<" "<<out[0]<<" "<<out[1]<<" "<<out[2]<<" "<<out[3]<<"\n";
 }
}
'''
def reference(x,rs,normal):
    # Independent causal discrete filtering of the capacitor using PWL integration.
    v=np.column_stack((x[:,0],x[:,0] if normal else x[:,1]))
    rt=100000+(2 if normal else 1)*rs; tau=rt*1e-8;dt=1/RATE
    e=np.exp(-dt/tau);b=(1-e)*tau/dt
    # y[n] is high-pass response for linearly interpolated input knots.
    z=np.column_stack([lfilter([b,-b],[1,-e],v[:,j])*100000/rt for j in range(2)])
    p=np.column_stack((z[:,0],-z[:,0],z[:,1],-z[:,1]))-THRESHOLD
    d=np.where(abs(p)<=EPS,-1,(p>0).astype(int))
    return z,d
def stimulus(amp):
    x=np.zeros((FRAMES,2))
    x[1:241,0]=amp;x[350:900,0]=-amp*.25
    x[20:180,1]=-amp*.5;x[400:600,1]=amp*.8
    x[1300:1320,0]=np.linspace(0,amp,20);x[1320:1500,0]=amp
    return x
def measure():
    rows=[]
    with TemporaryDirectory()as td:
        p=Path(td);src=p/"kernel.cpp";exe=p/"kernel";src.write_text(SOURCE)
        subprocess.run(["c++","-std=c++17","-O2","-ffp-contract=off",str(src),"-o",str(exe)],check=True,capture_output=True)
        for normal,rs,amp in itertools.product((False,True),(0.,1000.,10000.),(1.,5.)):
            x=stimulus(amp);z,d=reference(x,rs,normal)
            request=f"{rs} {RATE} {int(normal)} {FRAMES}\n"+"\n".join(f"{a:.17g} {b:.17g}"for a,b in x)+"\n"
            proc=subprocess.run([str(exe)],input=request,text=True,capture_output=True,check=True,timeout=30)
            got=np.array([[float(x)for x in line.split()]for line in proc.stdout.splitlines()])
            if got.shape!=(FRAMES,6)or not np.isfinite(got).all():raise ValueError("Incomplete compiled trace")
            err=float(np.max(abs(z-got[:,:2]))); mismatch=int(np.count_nonzero(d!=got[:,2:]))
            rows.append({"normalled_IN2":normal,"source_ohm":rs,"amplitude_v":amp,"max_voltage_error_v":err,
                         "decision_mismatches":mismatch,"threshold_ties":int(np.count_nonzero(d==-1)),
                         "active_counts":[int(np.count_nonzero(d[:,i]==1))for i in range(4)],
                         "numeric_pass":err<=LIMIT and mismatch==0,
                         "compiled_decision_sha256":sha256(got[:,2:].astype("i1").tobytes()).hexdigest()})
    return {"scope":"BMC069_compiled_diagnostic_original_RC_and_ideal_forced_threshold_signs",
            "rows":rows,"passes":sum(q["numeric_pass"]for q in rows),"rate_hz":RATE,"frames_per_case":FRAMES,
            "limit_v":LIMIT,"actual_TL074_comparator_dynamic_and_physical_jack_behavior_qualified":False,"plugin_or_whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
