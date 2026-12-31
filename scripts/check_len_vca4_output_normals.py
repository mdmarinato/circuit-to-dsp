"""Actual isolated translated TL074 Quad VCA output-current and normal mix.

Four independent authored current drives replace the unqualified SSI2164.
Ideal switched output contacts are explicit, no actual jack contact or
VCA gain model; fixed patched loads and original passive values.
"""
import argparse,itertools,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_vca4_topology import measure as topology
from scripts.check_len_adder_signal_reference import model_bytes,TL074_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.spice_decks import ac_responses
MASKS=list(itertools.product((False,True),repeat=3)) # True=normal closed; False=patched jack
FREQS=(20,100,1000,5000,10000,20000)
CURRENT=50e-6
LIMIT_DB=.1
LIMIT_DEG=2.
ZERO_LIMIT=1e-9
LOAD=100000

def audit(t):
    p={v["ref"]:v for v in t["ledger"]}
    for ch,ct,rf,ri,rs,ro,unit in ((1,15,15,17,20,23,"U4D"),(2,16,16,18,21,25,"U4C"),
                                  (3,19,36,40,46,48,"U5D"),(4,20,37,41,47,49,"U6D")):
        trans=f"Net-(C{ct}-Pad1)";minus=f"Net-({unit}--)";raw=f"Net-(R{rs}-Pad1)"
        for ref,val,nets in ((f"R{rf}","20K",{trans,f"SSI2164-OUT-{ch}"}),(f"C{ct}","100P",{trans,f"SSI2164-OUT-{ch}"}),
          (f"R{ri}","47K",{trans,minus}),(f"R{rs}","47K",{raw,minus}),(f"R{ro}","1K",{raw,f"OUT-{ch}"})):
            if p[ref]["value"]!=val or set(p[ref]["contacts"].values())!=nets:raise ValueError("Original output network differs: "+ref)
    for ch,ri,rf,rs,unit in ((1,19,22,24,"U5C"),(2,38,42,44,"U5B"),(3,39,43,45,"U6B")):
        m=f"Net-({unit}--)";buf=f"Net-(R{rf}-Pad1)"
        nextm=("Net-(U4C--)","Net-(U5D--)","Net-(U6D--)")[ch-1]
        for ref,val,nets in ((f"R{ri}","47K",{m,f"OUT-{ch}-NORMAL"}),(f"R{rf}","47K",{m,buf}),(f"R{rs}","47K",{buf,nextm})):
            if p[ref]["value"]!=val or set(p[ref]["contacts"].values())!=nets:raise ValueError("Original normal mix differs: "+ref)

def deck(model,mask,drive):
    lines=[".netlist","Vplus vp 0 12","Vminus vn 0 -12"]
    for ch in range(1,5):
        lines.extend([f"I{ch} 0 current{ch} AC {CURRENT if ch==drive else 0:.17g}",
          f"Xt{ch} 0 current{ch} vp vn trans{ch} TL074",f"Rtf{ch} trans{ch} current{ch} 20k",f"Ctf{ch} trans{ch} current{ch} 100p",
          f"Rsum{ch} trans{ch} sum{ch} 47k",f"Rof{ch} raw{ch} sum{ch} 47k",
          f"Xout{ch} 0 sum{ch} vp vn raw{ch} TL074",f"Rout{ch} raw{ch} out{ch} 1k"])
        if ch==4 or not mask[ch-1]:lines.append(f"Rload{ch} out{ch} 0 {LOAD}")
        if ch<4:
            if mask[ch-1]:lines.append(f"Vcontact{ch} out{ch} normal{ch} 0")
            lines.extend([f"Rni{ch} normal{ch} ninv{ch} 47k",f"Rnf{ch} nraw{ch} ninv{ch} 47k",
                          f"Xn{ch} 0 ninv{ch} vp vn nraw{ch} TL074",f"Rnext{ch} nraw{ch} sum{ch+1} 47k"])
    return "\n".join(lines+[model.strip(),".end",""])

def reference(mask,drive,f):
    prior=0j;out=[]
    for ch in range(1,5):
        direct=CURRENT*20000/(1+2j*np.pi*f*20000*100e-12) if ch==drive else 0j
        raw=direct+prior;load=47000 if ch<4 and mask[ch-1] else LOAD
        jack=raw*load/(load+1000);out.append(jack)
        prior=jack if ch<4 and mask[ch-1] else 0j
    return out

def measure(directory,model_path):
    audit(topology(directory));model=translate_linear_poly(model_bytes(model_path,TL074_SHA));cases=list(itertools.product(MASKS,range(1,5)))
    actual=ac_responses({str(i):deck(model,*v) for i,v in enumerate(cases)},FREQS,probes=("out1","out2","out3","out4"));rows=[]
    for i,(mask,drive) in enumerate(cases):
        for f,data in zip(FREQS,actual[str(i)]):
            for ch,(z,t) in enumerate(zip(data,reference(mask,drive,f)),1):
                r={"ideal_normal_closed":mask,"forced_current_channel":drive,"hz":f,"output_channel":ch,
                   "actual_complex":[float(z.real),float(z.imag)],"ideal_complex":[float(t.real),float(t.imag)]}
                if abs(t)==0:r.update(zero_target=True,absolute_error_v=float(abs(z)),**{"pass":bool(abs(z)<=ZERO_LIMIT)})
                else:
                    ratio=z/t;db=float(abs(20*np.log10(abs(ratio))));deg=float(abs(np.angle(ratio,deg=True)))
                    r.update(zero_target=False,error_db=db,error_deg=deg,**{"pass":db<=LIMIT_DB and deg<=LIMIT_DEG})
                rows.append(r)
    return {"scope":"actual_isolated_translated_TL074_original_quad_VCA_output_normal_mix_forced_current",
            "model_sha256":TL074_SHA,"forced_current_A":CURRENT,"patched_load_ohm":LOAD,"limit_db":LIMIT_DB,"limit_deg":LIMIT_DEG,"zero_limit_v":ZERO_LIMIT,
            "rows":rows,"actual_SSI2164_gain_qualified":False,"actual_jack_contacts_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);p.add_argument("--tl074",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.tl074),sort_keys=True,separators=(",",":"),allow_nan=False))
