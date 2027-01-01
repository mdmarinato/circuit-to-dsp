"""Conditional pitch-control DC sums using source potentiometer values."""
import itertools
import json
from pathlib import Path
from hashlib import sha256
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
TRACK=100000.
SERIES=(100000.,1000000.,100000.)
FB=100000.
LIMIT=1e-12
def reference(fractions,controls,octave,trim):
    currents=[]
    for f,v,r in zip(fractions,controls,SERIES):
        currents.append(f*v/(r+TRACK*f*(1-f)))
    currents.append(octave/(150000+trim))
    return currents,FB*sum(currents)
def kcl(fractions,controls,octave,trim):
    # Three loaded wipers in independent nodal equations; exact endpoints
    # are fixed nodes (no artificial minimum segment resistance).
    matrix=np.zeros((3,3)); b=np.zeros(3)
    for k,(f,v,r) in enumerate(zip(fractions,controls,SERIES)):
        if f==0 or f==1:
            matrix[k,k]=1.; b[k]=f*v
        else:
            up=TRACK*(1-f); down=TRACK*f
            matrix[k,k]=1/up+1/down+1/r
            b[k]=v/up
    w=np.linalg.solve(matrix,b)
    currents=[float(x/r)for x,r in zip(w,SERIES)]+[octave/(150000+trim)]
    # Independent current balance into first and second ideal inverting stages.
    m=np.array([[1/FB,0],[1/FB,1/FB]])
    a=np.linalg.solve(m,[-sum(currents),0.])
    return currents,float(a[1])
def measure():
    rows=[]
    for coarse,fine,cv,mod,pitch,trim in itertools.product((0.,.5,1.),(0.,1.),(.25,.75),(-5.,5.),(-2.,2.),(0.,12500.,25000.)):
        fractions=(coarse,fine,cv);controls=(5.,5.,mod)
        i,v=reference(fractions,controls,pitch,trim);a,g=kcl(fractions,controls,pitch,trim)
        e=max(abs(g-v),*(abs(x-y)for x,y in zip(i,a)))
        rows.append({"fractions":fractions,"control_top_v":controls,"one_volt_input_v":pitch,"trim_ohm":trim,
                     "reference_raw_v":v,"actual_raw_v":g,"actual_currents_a":a,"error":e,"numeric_pass":e<=LIMIT,
                     "raw_above_nominal_ADC_5v":g>5,"raw_below_0v":g<0})
    return {"scope":"BMC117_source_DC_pitch_sum_under_ideal_virtual_grounds_and_forced_sources",
            "visible_roles_sha256":sha256((ROOT/"database/source-revision-audits/bmc117-visible-roles-1100.json").read_bytes()).hexdigest(),
            "rows":rows,"passes":sum(q["numeric_pass"]for q in rows),"limit":LIMIT,
            "above_5v":sum(q["raw_above_nominal_ADC_5v"]for q in rows),"below_0v":sum(q["raw_below_0v"]for q in rows),
            "one_volt_analog_gain_bounds":[100000/175000,100000/150000],"actual_pot_taper_clamps_ADC_firmware_pitch_law_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
