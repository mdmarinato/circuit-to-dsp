"""Independent ngspice DC and numerical ADAA checks for the native drive stage."""
import ctypes as c
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from circuit2dsp.spice_runtime import load_spice
from circuit2vult.drive_factory import compile_drive, emit_drive_c, solve

FIXTURE = ROOT / "fixtures/factory/antiparallel-drive.cir"
# Intentionally independent literal reference. The worker never runs a user deck.
ORACLE = ["Independent 27 C symmetric Shockley transfer", "Vin in 0 0",
          "Rtest in out 4700", "D1 out 0 Dref", "D2 0 out Dref",
          ".model Dref D(IS=2e-9 N=1.8)", ".temp 27",
          ".options tnom=27 gmin=1e-15 reltol=1e-9 abstol=1e-14 vntol=1e-10",
          ".dc Vin -2 2 0.005", ".end"]


class Vec(c.Structure):
    _fields_ = [("name",c.c_char_p),("type",c.c_int),("flags",c.c_short),
                ("real",c.POINTER(c.c_double)),("imag",c.c_void_p),("length",c.c_int)]


class State(c.Structure):
    _fields_ = [("previous",c.c_double),("area",c.c_double),("primed",c.c_int)]


def reference(deck):
    spice = load_spice()
    assert spice.ngSpice_Init(*([None]*7))==0
    spice.ngGet_Vec_Info.argtypes=[c.c_char_p]
    spice.ngGet_Vec_Info.restype=c.POINTER(Vec)
    src=(c.c_char_p*(len(deck)+1))(*(line.encode("ascii") for line in deck),None)
    assert spice.ngSpice_Circ(src)==0
    assert spice.ngSpice_Command(b"run")==0

    def get(key):
        vec=spice.ngGet_Vec_Info(key).contents
        return np.ctypeslib.as_array(vec.real,shape=(vec.length,)).copy()

    vin,out=get(b"in"),get(b"out")
    spice.ngSpice_Command(b"destroy all")
    assert len(vin)==801 and np.all(np.isfinite(out))
    return vin,out


def native(directory,data,name):
    src=Path(directory)/f"{name}.c"
    out=src.with_suffix(".so")
    src.write_text(emit_drive_c(compile_drive(data)),encoding="ascii")
    subprocess.run(["cc","-std=c99","-O2","-Wall","-Wextra","-Werror","-pedantic",
                    "-shared","-fPIC",str(src),"-lm","-o",str(out)],check=True)
    lib=c.CDLL(str(out))
    lib.drive_transfer.argtypes,lib.drive_transfer.restype=[c.c_double],c.c_double
    lib.drive_next.argtypes,lib.drive_next.restype=[c.POINTER(State),c.c_double],c.c_double
    lib.drive_reset.argtypes,lib.drive_reset.restype=[c.POINTER(State)],None
    return lib, hashlib.sha256(src.read_bytes()).hexdigest()


def alias_ratio(wave,hz,rate):
    p=abs(np.fft.rfft(wave))**2
    harmonics=np.arange(hz,rate//2+1,hz)
    return (p.sum()-p[0]-p[harmonics].sum())/p[hz]


if __name__=="__main__":
    data=FIXTURE.read_bytes()
    model=compile_drive(data)
    with TemporaryDirectory() as dir:
        lib,c_hash=native(dir,data,"nominal")
        vin,out=reference(ORACLE)
        c_out=np.array([lib.drive_transfer(x) for x in vin])
        err=np.max(abs(c_out-out))
        assert err<2e-5 and np.all(np.diff(c_out)>0)
        assert np.max(abs(c_out+c_out[::-1]))<1e-10
        assert lib.drive_transfer(0)==0
        assert np.all(abs(c_out)<=abs(vin)+1e-12)
        assert abs(lib.drive_transfer(1e-4)/1e-4 - 1/(1+model.scale/model.thermal))<1e-8
        assert np.max(abs(c_out-np.array([solve(model,x) for x in vin])))<1e-12
        alt,_=native(dir,data.replace(b"4.7k",b"10k"),"changed")
        _,alternate=reference([r.replace("4700","10000") for r in ORACLE])
        alt_response=np.array([alt.drive_transfer(x) for x in vin])
        alt_err=np.max(abs(alt_response-alternate))
        mutant=np.max(abs(alt_response-out))
        assert alt_err<2e-5 and mutant>.025
        _,wrong=reference([r.replace("D2 0 out","D2 out 0") for r in ORACLE])
        reversed_error=np.max(abs(c_out-wrong))
        assert reversed_error>.5
        # Independent Gauss–Legendre integration of the pointwise transfer across an
        # input interval; ADAA is not supposed to match point sampling.
        intervals=[(-1.4,.9),(.8,.11),(.2,.20005),(.20005,.200051),(0.,0.)]
        area_errors=[]
        for xa,xb in intervals:
            state=State()
            lib.drive_next(c.byref(state),xa)
            y=lib.drive_next(c.byref(state),xb)
            nodes,weights=np.polynomial.legendre.leggauss(128)
            probes=.5*(xa+xb)+.5*(xb-xa)*nodes
            expected=.5*np.dot(weights,[lib.drive_transfer(x) for x in probes])
            area_errors.append(abs(y-expected))
        assert max(area_errors)<1e-8
        state=State()
        assert lib.drive_next(c.byref(state),.6)!=0
        assert lib.drive_next(c.byref(state),float("nan"))==0
        assert lib.drive_next(c.byref(state),.4)==lib.drive_transfer(.4)
        assert lib.drive_next(c.byref(state),.4)==lib.drive_transfer(.4)
        lib.drive_reset(c.byref(state))
        assert not state.primed
        reports=[]
        for rate in (44100,48000,96000):
            for hz in (3371,7313):
                x=1.3*np.sin(2*np.pi*hz*np.arange(rate+1)/rate)
                raw=np.array([lib.drive_transfer(v) for v in x[1:]])
                state=State()
                aa=np.array([lib.drive_next(c.byref(state),v) for v in x])[1:]
                less=10*np.log10(alias_ratio(raw,hz,rate)/alias_ratio(aa,hz,rate))
                loss=20*np.log10(abs(np.fft.rfft(aa)[hz]/np.fft.rfft(raw)[hz]))
                assert np.max(abs(aa)) <= np.max(abs(raw))+1e-8
                assert less>4 and -.7<loss<=0
                reports.append(dict(hz=hz,rate=rate,alias_reduction_db=less,fundamental_change_db=loss))
        for bad in (
                data.replace(b"0 out DNOM",b"out 0 DNOM"),
                data.replace(b"IS=2n",b"IS=2n CJO=2p"),
                data.replace(b"out 4.7k",b"0 4.7k"),
                data.replace(b".end",b".include other.lib\n.end"),
                data.replace(b".end",b"C0 out 0 10n\n.end"),
                data.replace(b".end",b".temp 80\n.end"),
        ):
            try:
                compile_drive(bad)
            except ValueError:
                continue
            raise AssertionError("Wrong drive topology admitted")
    print(json.dumps(dict(source_sha256=hashlib.sha256(data).hexdigest(),c_sha256=c_hash,
        dc_points=len(vin),max_dc_error_volts=float(err),variant_error_volts=float(alt_err),
        wrong_resistor_error_volts=float(mutant),wrong_orientation_error_volts=float(reversed_error),
        max_adaa_integral_error_volts=float(max(area_errors)),alias_controls=reports,
        rejected_variants=6),indent=2))
