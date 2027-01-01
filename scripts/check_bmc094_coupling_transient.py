"""Actual loaded PWL transient versus independent two-state FOH passive equations."""
import json
import math
import sys
from hashlib import sha256
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc094_coupling_boundary import deck, C1, C2, PROBES, SHUNTS
from scripts.spice_decks import diode_probes

PRIOR="08d3117144ae2bcfbcd999fae37dbe6207e34e4e2c1e4e127e9af1e6247c9ef3"
RATE=48000
FRAMES=19200
HOLD=4800
LOADS=(600.,2000.,10000.,100000.)
LIMIT=2e-5


def stimulus():
    signal=np.zeros(FRAMES)
    signal[1:HOLD+1]=.1
    signal[HOLD+1:2*HOLD+1]=-.04
    return signal


def transient_deck(load,shunts,*,mutant=False):
    raw=deck((1.,-1.),load,shunts,mutant=mutant)
    lines=[l for l in raw.splitlines()[1:] if l and l!=".end" and not l.startswith("Vdrive")]
    return "\n".join([".netlist","Epositive srcp 0 in 0 1","Enegative srcn 0 in 0 -1",*lines,".end",""])


def reference(load,shunts,signal):
    diff=1/load
    g=np.array([[diff+1/shunts[0],-diff],[-diff,diff+1/shunts[1]]])
    b=np.linalg.inv(np.eye(2)+100*g)
    a=g@b/(C1+C2)
    eigen,u=np.linalg.eigh(a)
    if not np.all(eigen>0):
        raise ValueError("Receiver load lacks positive DC reference")
    dt=1/RATE
    tau=1/eigen
    rise=-np.expm1(-dt*eigen)
    decay=1-rise
    d=np.column_stack([signal,-signal])@u
    s=np.zeros(2)
    result=[]
    for j,row in enumerate(d):
        if j:
            slope=(row-d[j-1])/dt
            s=decay*s+rise*d[j-1]+slope*(dt-tau*rise)
        result.append(b@u@(row-s))
    return tau,np.asarray(result)


def measure():
    raw=(ROOT/"database/source-revision-audits/bmc094-coupling-boundary-711.json").read_bytes()
    if sha256(raw).hexdigest()!=PRIOR:
        raise ValueError("Exact passive receipt differs")
    signal=stimulus()
    rows=[]
    for load in LOADS:
        for shunts in SHUNTS:
            _,_,sample=diode_probes(transient_deck(load,shunts),signal,RATE,PROBES,sweep=False)
            actual=np.column_stack([sample[p]for p in PROBES])
            tau,want=reference(load,shunts,signal)
            error=float(np.max(abs(actual-want)))
            rows.append({"load_ohm":load,"side_shunts_ohm":shunts,"modal_time_constants_s":tau.tolist(),
                         "actual_sha256":sha256(actual.astype("<f8").tobytes()).hexdigest(),
                         "max_error_v":error,"max_differential_v":float(np.max(abs(actual[:,0]-actual[:,1]))),
                         "max_common_v":float(np.max(abs((actual[:,0]+actual[:,1])/2))),"pass":error<=LIMIT})
    _,_,sample=diode_probes(transient_deck(2000.,SHUNTS[0],mutant=True),signal,RATE,PROBES,sweep=False)
    _,want=reference(2000.,SHUNTS[0],signal)
    err=float(np.max(abs(np.column_stack([sample[p]for p in PROBES])-want)))
    if err<=LIMIT:raise ValueError("Series capacitor mutation escaped")
    g=np.array([[1.,-1.],[-1.,1.]])
    return {"scope":"BMC094_parallel_coupling_two_state_PWL_forced_drivers_grounded_receivers",
            "prior_receipt_sha256":PRIOR,"sample_rate_hz":RATE,"frames_per_case":FRAMES,
            "positive_hold_frames":HOLD,"negative_hold_frames":HOLD,"limit_v":LIMIT,
            "rows":rows,"passes":sum(r["pass"]for r in rows),"series_mutant_error_v":err,
            "pure_differential_DC_conductance_rank":int(np.linalg.matrix_rank(g)),
            "pure_differential_DC_absolute_reference_qualified":False,
            "actual_capacitor_and_driver_qualified":False,"whole_circuit_DSP_qualified":False,
            "physical_fidelity":"not_run"}


if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
