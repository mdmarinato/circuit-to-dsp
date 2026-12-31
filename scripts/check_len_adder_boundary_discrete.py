"""Actual Vult JS/native signal and stable proper loaded-port sections.

Only the exact three independently qualified combined source/load boundaries.
Keep the signal's 40 kHz normalization separate from the impedance's 1 MHz
normalization. Nominal and bilinear-mapped AC comparisons are separate.
"""
import argparse
import json
import math
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from circuit2dsp.len_adder_fit import joint_source,RATES,sections
from scripts.check_len_adder_discrete import render
from scripts.check_len_adder_signal_reference import checked_source,model_bytes,TL072_SHA,TL074_SHA,deck,PROBES,LOADS
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.check_len_adder_fit import LIMITS
from scripts.check_len_adder_source_loading import correction as source_correction
from scripts.check_len_adder_load_stability import load_transfer
from scripts.check_len_adder_proper_combined import BOUNDARIES
from scripts.check_len_adder_proper_impedance import SCALE_HZ
from scripts.spice_decks import ac_responses

N=16384
FREQS=(125,500,1000,5000,10000,20000,30000,40000)
FIT=ROOT/"database/source-revision-audits/len-adder-fit-204.json"
ZFIT=ROOT/"database/source-revision-audits/len-adder-proper-impedance-217.json"


def paired_roots(poly):
    r=np.polynomial.polynomial.polyroots(poly)
    real=sorted(float(v.real) for v in r if abs(v.imag)<1e-10)
    positive=[v for v in r if v.imag>=1e-10];negative=[v for v in r if v.imag<=-1e-10]
    if (len(r)!=4 or len(real)!=2 or len(positive)!=1 or len(negative)!=1
            or not np.isfinite(r).all() or not np.isclose(positive[0],negative[0].conjugate(),rtol=1e-10,atol=1e-10)):
        raise ValueError("Proper measured pole/zero pairing differs.")
    return (np.asarray(real,dtype=complex),np.asarray([positive[0],negative[0]]))


def load_sections(fit,baseline,load,rate):
    if rate not in RATES:raise ValueError("Unsupported study sample rate.")
    c=load_transfer(fit,baseline,load)
    if c["status"]=="identity":return ()
    if c["status"]!="stable":raise ValueError("Unstable proper load correction.")
    zp=paired_roots(c["numerator"]);pp=paired_roots(c["denominator"])
    k=rate/(math.pi*SCALE_HZ)
    sections_out=[]
    for z,p in zip(zp,pp):
        zd=(k+z)/(k-z);pd=(k+p)/(k-p)
        if not np.isfinite(zd).all() or not np.isfinite(pd).all() or np.any(abs(pd)>=1):
            raise ValueError("Unstable or nonfinite mapped load correction.")
        b=np.array([1.,-float(zd.sum().real),float(zd.prod().real)])
        a=np.array([1.,-float(pd.sum().real),float(pd.prod().real)])
        sections_out.append((b,a))
    dc=float(c["numerator"][0]/c["denominator"][0])
    for b,a in sections_out:dc*=float(a.sum()/b.sum())
    # Scale first section to the fitted DC transfer, not a new gain estimate.
    sections_out[0]=(sections_out[0][0]*dc,sections_out[0][1])
    return tuple(sections_out)


def combined_source(pop,port_fits,rate,boundary,mask=(True,)*6):
    if tuple(boundary) not in BOUNDARIES:raise ValueError("Unqualified exact source/load boundary.")
    if len(port_fits)!=2:raise ValueError("Require both independent loaded port fits.")
    src,l1,l2=boundary
    base=joint_source(pop,rate,mask)
    ratio=source_correction(src)
    # Preserve the original signal sections; insert explicit source and load
    # sections only at their known terminal boundaries.
    for i in range(1,7):
        if mask[i-1]:
            marker=f"  val u{i} = x{i};"
            if base.count(marker)!=1:raise ValueError("Signal input seam differs.")
            base=base.replace(marker,f"  val u{i} = {ratio:.17e} * x{i};")
    mem=[];body=[];outputs=[]
    for side,load in enumerate((l1,l2),1):
        name=f"bus{side}"
        body.append(f"  val {name} = "+("y1 + y2 + y3;" if side==1 else "y4 + y5 + y6;"))
        for j,(b,a) in enumerate(load_sections(port_fits[side-1],LOADS[side-1],load,rate),1):
            state=f"port{side}s{j}";y=f"port{side}y{j}"
            mem.extend((f"  mem {state}a;",f"  mem {state}b;"))
            body.extend((f"  val {y} = {b[0]:.17e} * {name} + {state}a;",
                         f"  {state}a = {b[1]:.17e} * {name} - {a[1]:.17e} * {y} + {state}b;",
                         f"  {state}b = {b[2]:.17e} * {name} - {a[2]:.17e} * {y};"))
            name=y
        outputs.append(name)
    marker="  val u1 = "
    if base.count(marker)!=1:raise ValueError("Signal state seam differs.")
    base=base.replace(marker,"\n".join(mem)+"\n"+marker)
    marker="  return (y1 + y2 + y3, y4 + y5 + y6);"
    if base.count(marker)!=1:raise ValueError("Signal output seam differs.")
    return base.replace(marker,"\n".join(body)+f"\n  return ({', '.join(outputs)});")


def measure(m74,m72):
    fits=json.loads(FIT.read_text())["results"]
    zrows=json.loads(ZFIT.read_text())["results"]
    obs=[];impl=[]
    for boundary in BOUNDARIES:
        src,l1,l2=boundary
        decks={f"{rail}-{driver}":deck(m74,m72,(True,)*6,driver,rail,source_ohm=src,loads=(l1,l2))
               for rail in (12,15) for driver in range(1,7)}
        for rate in RATES:
            fs=[f for f in FREQS if f<rate/2]
            mapped=[rate/np.pi*np.tan(np.pi*f/rate) for f in fs]
            ref_freq=sorted(set(fs+[m for m in mapped if m<=40000]))
            refs=ac_responses(decks,ref_freq,probes=PROBES)
            angles=np.exp(-2j*np.pi*np.outer(np.asarray(fs)/rate,np.arange(N)))
            for rail in (12,15):
                pop=[r for r in fits if r["rail_v"]==rail and r["denominator_order"]==3]
                z=[r["fit"] for r in zrows if r["rail_v"]==rail and r["order"]==4 and r["qualified_for_discrete_study"]]
                js,native=render(combined_source(pop,z,rate,boundary),N)
                impl.append({"boundary":boundary,"rate":rate,"rail":rail,"max_JS_native_impulse_error":float(np.max(abs(js-native))),
                    "JS_cross_bus":float(max(np.max(abs(js[:3,:,1])),np.max(abs(js[3:,:,0])))),
                    "native_cross_bus":float(max(np.max(abs(native[:3,:,1])),np.max(abs(native[3:,:,0])))),
                    "max_JS_tail":float(np.max(abs(js[:,-64:,:]))),"max_native_tail":float(np.max(abs(native[:,-64:,:])))})
                for driver,r in enumerate(pop,1):
                    side=(driver-1)//3
                    target=np.asarray(refs[f"{rail}-{driver}"])
                    for j,f in enumerate(fs):
                        w=np.exp(-2j*np.pi*f/rate)
                        theory=source_correction(src)
                        for b,a in (*sections(r["fit"],rate),*load_sections(z[side],LOADS[side],(l1,l2)[side],rate)):
                            theory*=np.polynomial.polynomial.polyval(w,b)/np.polynomial.polynomial.polyval(w,a)
                        vjs=angles[j]@js[driver-1,:,side];vn=angles[j]@native[driver-1,:,side]
                        row={"boundary":boundary,"rate":rate,"rail":rail,"driver":driver,"nominal_hz":f,"mapped_hz":float(mapped[j]),
                             "JS_formula_abs_error":float(abs(vjs-theory)),"native_formula_abs_error":float(abs(vn-theory))}
                        for label,fref in (("nominal",f),("mapped",mapped[j])):
                            if fref>40000:row[label]={"status":"outside_fit_coverage"};continue
                            h=target[ref_freq.index(fref),side]
                            errs=[]
                            for v in (vjs,vn):
                                t=v/h;errs.append([float(abs(20*np.log10(abs(t)))),float(abs(np.angle(t,deg=True)))])
                            row[label]={"JS":errs[0],"native":errs[1],"JS_pass":all(a<=b for a,b in zip(errs[0],LIMITS)),
                                        "native_pass":all(a<=b for a,b in zip(errs[1],LIMITS))}
                        obs.append(row)
    return {"scope":"actual_source_and_proper_output_load_discrete_diagnostic_only",
            "boundaries":BOUNDARIES,"rates":RATES,"frequency_hz":FREQS,"impulse_samples":N,"limits_db_deg":LIMITS,
            "nyquist_refusals":[{"rate":rate,"frequency_hz":f} for rate in RATES for f in FREQS if f>=rate/2],
            "observations":obs,"implementation":impl,"whole_circuit_DSP_qualified":False,
            "original_vendor_model_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--tl074",type=Path,required=True);p.add_argument("--tl072",type=Path,required=True)
    a=p.parse_args();checked_source(a.directory)
    m74=translate_linear_poly(model_bytes(a.tl074,TL074_SHA));m72=translate_linear_poly(model_bytes(a.tl072,TL072_SHA))
    print(json.dumps(measure(m74,m72),indent=2,allow_nan=False))
