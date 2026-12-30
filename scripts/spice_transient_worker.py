"""Internal one-deck ngspice transient/DC reference worker."""
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

import numpy as np

from circuit2dsp.spice_runtime import load_spice

NODE=re.compile(r"[a-z0-9_]+")


def measure(deck,stimulus,sample_rate,probes,sweep):
    stimulus=np.asarray(stimulus,dtype=float)
    if (type(deck) is not str or stimulus.ndim!=1 or len(stimulus)<2 or not np.isfinite(stimulus).all()
            or not np.isfinite(sample_rate) or sample_rate<=0 or type(sweep) is not bool
            or not probes or len(set(probes))!=len(probes)
            or any(type(n) is not str or not NODE.fullmatch(n) or n in {"0","in"} for n in probes)):
        raise ValueError("Invalid isolated transient reference request.")
    if not sweep and stimulus[0]!=0.:
        raise ValueError("Reactive comparisons must start at zero input.")
    spice=load_spice()
    spice.ngSpice_Init(*([None]*7))

    def command(text):
        if spice.ngSpice_Command(text.encode()):
            raise RuntimeError(f"ngspice command failed: {text}")

    times=np.arange(len(stimulus))/sample_rate
    step=1/sample_rate
    expressions=" ".join(f"v({node})" for node in probes)
    with TemporaryDirectory() as tmp:
        path=Path(tmp)/"diodes.cir"
        path.write_text(deck)
        command(f"source {path}")
        command("unset wr_singlescale")
        command("set numdgt=16")

        def read(analysis,name):
            output=Path(tmp)/name
            command(analysis)
            command(f"wrdata {output} v(in) {expressions}")
            data=np.loadtxt(output)
            if data.ndim!=2 or data.shape[1]!=2+2*len(probes) or not np.isfinite(data).all():
                raise ValueError("Incomplete ngspice trace.")
            return data[:,0],data[:,1],{node:data[:,3+2*i] for i,node in enumerate(probes)}

        dc_in=dc_out=None
        if sweep:
            _,dc_in,dc_out=read("dc vin -1 1 0.01","dc.txt")
            if len(dc_in)!=201 or not np.allclose(dc_in,np.linspace(-1,1,201),atol=1e-9,rtol=0):
                raise ValueError("Unexpected DC sweep.")
        max_step=step/(4 if sweep else 32)
        t,vin,vout=read(f"tran {step:.16g} {times[-1]:.16g} 0 {max_step:.16g}","audio.txt")
        if (t[0]>0 or t[-1]<times[-1]-1e-12 or not np.all(np.diff(t)>0)
                or not np.allclose(np.interp(times,t,vin),stimulus,atol=1e-7,rtol=0)):
            raise ValueError("Transient stimulus does not match the Vult samples.")
        return {"dc_in":None if dc_in is None else dc_in.tolist(),
                "dc_out":None if dc_out is None else {node:values.tolist() for node,values in dc_out.items()},
                "audio":{node:np.interp(times,t,y).tolist() for node,y in vout.items()}}


def main():
    request=json.load(sys.stdin)
    result=measure(request["deck"],request["stimulus"],request["sample_rate"],request["probes"],request["sweep"])
    print(json.dumps(result,allow_nan=False))


if __name__=="__main__":
    main()
