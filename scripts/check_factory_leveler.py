"""Use matched-starting-gain test and a hand-authored ngspice reference."""
import ctypes as c
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_factory_compressor import Vec
from circuit2dsp.spice_runtime import load_spice
from circuit2vult.memory_factory import compile_leveler, emit_leveler_c

SOURCE=(ROOT/"fixtures/factory/two-reservoir-leveler.cir").read_bytes()
REF = ["Independent two-reservoir RC reference",
       "Babs absnode 0 V=abs(v(in))",
       "R1 absnode f 35000", "C1 f 0 1e-6",
       "R2 absnode s 650000", "C2 s 0 1e-6",
       "Btestgain g 0 V=exp(-1.8*v(f)-.85*v(s))",
       "Btestout out 0 V=v(g)*v(in)",
       ".options reltol=1e-8 abstol=1e-12 vntol=1e-10"]


class State(c.Structure):
    _fields_=[(n,c.c_double) for n in ("fast","slow","a","b")]


def library(data,folder,stem):
    src=Path(folder,stem+".c")
    so=src.with_suffix(".so")
    src.write_text(emit_leveler_c(compile_leveler(data)))
    subprocess.run(["cc","-std=c99","-Wall","-Wextra","-Werror","-pedantic","-O2",
                    "-shared","-fPIC",str(src),"-lm","-o",str(so)],check=True)
    lib=c.CDLL(str(so))
    p=c.POINTER(State)
    lib.leveler_init.argtypes,lib.leveler_init.restype=[p,c.c_double],c.c_int
    lib.leveler_gain.argtypes,lib.leveler_gain.restype=[p],c.c_double
    lib.leveler_reset.argtypes,lib.leveler_reset.restype=[p],None
    lib.leveler_next.argtypes,lib.leveler_next.restype=[p,c.c_double],c.c_double
    return lib,hashlib.sha256(src.read_bytes()).hexdigest()


def native(lib,rate,drive,block):
    s=State()
    assert lib.leveler_init(c.byref(s),rate)
    y=np.empty((4,len(drive)))
    for begin in range(0,len(drive),block):
        for i in range(begin,min(begin+block,len(drive))):
            f,slow,g=s.fast,s.slow,lib.leveler_gain(c.byref(s))
            out=lib.leveler_next(c.byref(s),drive[i])
            y[:,i]=(f,slow,g,out)
    lib.leveler_reset(c.byref(s))
    assert lib.leveler_gain(c.byref(s))==1
    return y


def spice(rate,drive,step=8,variant=False):
    time=np.arange(len(drive))/rate
    knots=["Vin in 0 PWL(0 0"]
    for i in np.flatnonzero(np.diff(drive))+1:
        t=time[i]
        knots.append(f"+ {t-1e-9:.15g} {drive[i-1]:.17g} {t:.15g} {drive[i]:.17g}")
    knots.append(f"+ {time[-1]+1/rate:.15g} {drive[-1]:.17g})")
    lines=REF if not variant else [s.replace("650000","1000000") for s in REF]
    rows=lines+knots+[f".tran {1/rate:.15g} {time[-1]+1/rate:.15g} 0 {1/(rate*step):.15g} uic",".end"]
    model=load_spice()
    assert model.ngSpice_Init(*([None]*7))==0
    model.ngGet_Vec_Info.argtypes=[c.c_char_p]
    model.ngGet_Vec_Info.restype=c.POINTER(Vec)
    deck=(c.c_char_p*(len(rows)+1))(*(s.encode() for s in rows),None)
    assert model.ngSpice_Circ(deck)==0
    assert model.ngSpice_Command(b"run")==0
    def trace(name):
        t=model.ngGet_Vec_Info(name.encode()).contents
        return np.ctypeslib.as_array(t.real,shape=(t.length,))
    ts=trace("time")
    assert ts[-1]>=time[-1] and len(ts)>len(time)
    y=np.array([np.interp(time+(2e-8 if n=="out" else 0),ts,trace(n),left=0 if n!="g" else 1)
                for n in ("f","s","g","out")])
    model.ngSpice_Command(b"destroy all")
    return y


def pair(rate):
    def effective(t):
        return 1.8*(-math.expm1(-t/.035))+.85*(-math.expm1(-t/.65))
    short,long=.09,.90
    magnitude=.9
    second=magnitude*effective(short)/effective(long)
    def stimulus(duration,level):
        n=round(.015*rate); t=round(duration*rate)
        return np.r_[np.zeros(n),np.full(t,level),np.full(round(.50*rate),-.02)],n+t
    return stimulus(short,magnitude),stimulus(long,second)


if __name__=="__main__":
    evidence=[]
    with TemporaryDirectory() as folder:
        lib,digest=library(SOURCE,folder,"leveler")
        for rate in (44100,48000,96000):
            pieces=[]
            max_error=np.zeros(4)
            for drive,start in pair(rate):
                ref=spice(rate,drive)
                actual=native(lib,rate,drive,257)
                np.testing.assert_array_equal(actual,native(lib,rate,drive,1))
                np.testing.assert_array_equal(actual[:3],native(lib,rate,-drive,128)[:3])
                assert np.all(np.diff(actual[2,start:])>=0)
                max_error=np.maximum(max_error,np.max(abs(actual-ref),axis=1))
                pieces.append(actual[2,start:])
            assert np.max(max_error)<2e-5,max_error
            shorter,longer=pieces
            mismatch=abs(20*np.log10(shorter[0]/longer[0]))
            timed_db=[float(20*np.log10(shorter[round(rate*t)]/longer[round(rate*t)]))
                      for t in (.1,.2,.3)]
            assert mismatch<.01 and min(timed_db)>.9,(mismatch,timed_db)
            # Fit one ordinary release pole to the short history's exact
            # starting gain and 100 ms value. It predicts both histories
            # independently, but they are indistinguishable at matched gain.
            floor=(1.8+.85)*.02
            x_short=-np.log(shorter)
            x_long=-np.log(longer)
            tau=-.1/math.log((x_short[round(.1*rate)]-floor)/(x_short[0]-floor))
            t=np.arange(len(shorter))/rate
            fixed_short=floor+(x_short[0]-floor)*np.exp(-t/tau)
            fixed_long=floor+(x_long[0]-floor)*np.exp(-t/tau)
            assert np.max(abs(fixed_short-fixed_long))*20/np.log(10)<.01
            assert abs(fixed_long[round(.2*rate)]-x_long[round(.2*rate)])*20/np.log(10)>1.
            evidence.append(dict(rate=rate,matched_start_mismatch_db=mismatch,
                                 recovery_difference_db_100_200_300ms=timed_db,
                                 max_fast_slow_gain_output_error=max_error.tolist()))
        drive,start=pair(48000)[1]
        alternate,_=library(SOURCE.replace(b"650k",b"1meg"),folder,"variant")
        variant=native(alternate,48000,drive,64)
        assert np.max(abs(variant-spice(48000,drive,variant=True)))<2e-5
        refined=spice(48000,drive,16,variant=True)
        assert np.max(abs(variant-refined))<2e-5
        error=float(np.max(abs(variant-native(lib,48000,drive,64))))
        assert error>.03
        for altered in (
            SOURCE.replace(b"650k",b"35k"),
            SOURCE.replace(b"-0.85",b"-0"),
            SOURCE.replace(b"Cslow slow 0",b"Cslow fast 0"),
            SOURCE.replace(b"Rslow rect slow",b"Rslow fast slow"),
            SOURCE.replace(b"out 0 v=v(in)",b"out 0 v=v(rect)"),
            SOURCE.replace(b".end",b".include lighting.lib\n.end"),
        ):
            try:
                compile_leveler(altered)
            except ValueError:
                continue
            raise AssertionError("Invalid state or topology accepted")
    print(json.dumps(dict(c_sha256=digest,source_sha256=hashlib.sha256(SOURCE).hexdigest(),
                          variant_separation=error,cases=evidence,negative_topologies=6),indent=2))
