"""Isolated archived ROOM SVF init and finite signal recurrence."""
import argparse
import json
import math
import struct
import sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_super_room_intake import pinned
from scripts.check_super_chorus_archive import load_payload
from scripts.check_super_chorus_signal_host import f,bits

INIT=0x08000218
TICK=0x08000264
RETURN=0x0800fff0
STATE=0x20009000
STACK=0x2000fff0
PROFILES=((20.,.707),(8000.,.707),(250.,.8),(2500.,.8),(30000.,.7),(8000.,.8),(0.,.25),(5095.,.5),(5096.,.5))
SIGNALS=("impulse","alternating","zero")
STEPS=64

def signal(kind,i):
    if kind=="impulse":return 100. if i==0 else 0.
    if kind=="alternating":return f((i*19%137-68)*.25)
    return 0.

def init_coefficients(freq,q,mode):
    if mode=="archived":
        a=f(f(freq)*struct.unpack("<f",struct.pack("<I",0x394dc876))[0]) if f(freq)<=struct.unpack("<f",struct.pack("<I",0x459f3c54))[0] else 1.
    else:a=min(1.,f(f(f(freq)*f(6.28))/32000.))
    return f(freq),a,f(1./max(f(q),.5))

def update(x,state,mode):
    _,_,_,d1,d2,freq,a,q=state
    if mode=="archived":
        low=f(a*d1+d2);high=f(f(x-d1*q)-low);band=f(a*high+d1)
    else:
        low=f(d2+f(a*d1));high=f(f(x-low)-f(q*d1));band=f(f(a*high)+d1)
    return (low,high,band,band,low,freq,a,q)

def evaluate(elf):
    import unicorn as u
    from unicorn import arm_const as a
    if u.__version__!="2.1.4":raise ValueError("Unreviewed emulator")
    _,img=load_payload(elf)
    if struct.unpack_from("<II",img,0x25c)!=(0x459f3c54,0x394dc876):raise ValueError("Original archive init literals differ")
    uc=u.Uc(u.UC_ARCH_ARM,u.UC_MODE_THUMB|u.UC_MODE_MCLASS);uc.ctl_set_cpu_model(a.UC_CPU_ARM_CORTEX_M4)
    uc.mem_map(0x08000000,0x10000,u.UC_PROT_ALL);uc.mem_write(0x08000000,img);uc.mem_protect(0x08000000,0x10000,u.UC_PROT_READ|u.UC_PROT_EXEC)
    uc.mem_map(STATE,0x1000,u.UC_PROT_READ|u.UC_PROT_WRITE)
    uc.reg_write(a.UC_ARM_REG_C1_C0_2,0xf<<20);uc.reg_write(a.UC_ARM_REG_FPEXC,0x40000000)
    count=0;entry=INIT;maximum=0;rows=[]
    def code(uc,addr,size,_):
        nonlocal count
        if not entry<=addr or addr+size>entry+(76 if entry==INIT else 54):raise ValueError("Unexpected SVF code")
        count+=1
    def write(uc,access,addr,size,val,_):
        allowed=(20,24,28)if entry==INIT else (0,4,8,12,16)
        if size!=4 or addr-STATE not in allowed:raise ValueError("Unexpected SVF state write")
    uc.hook_add(u.UC_HOOK_CODE,code);uc.hook_add(u.UC_HOOK_MEM_WRITE,write)
    def call(addr,x,y=0.):
        nonlocal entry,count,maximum
        entry=addr;count=0
        uc.reg_write(a.UC_ARM_REG_SP,STACK);uc.reg_write(a.UC_ARM_REG_LR,RETURN|1);uc.reg_write(a.UC_ARM_REG_FPSCR,0)
        uc.reg_write(a.UC_ARM_REG_R0,STATE);uc.reg_write(a.UC_ARM_REG_S0,struct.unpack("<I",bits(x))[0]);uc.reg_write(a.UC_ARM_REG_S1,struct.unpack("<I",bits(y))[0])
        uc.emu_start(addr|1,RETURN,count=100)
        if uc.reg_read(a.UC_ARM_REG_PC)!=RETURN or not 0<count<100:raise ValueError("SVF did not safely return")
        maximum=max(maximum,count)
        return struct.unpack("<8f",uc.mem_read(STATE,32))
    for freq,quality in PROFILES:
        for kind in SIGNALS:
            uc.mem_write(STATE,b"\0"*32)
            archived=call(INIT,freq,quality)
            arch=(0.,)*5+init_coefficients(freq,quality,"archived")
            src=(0.,)*5+init_coefficients(freq,quality,"source")
            if struct.pack("<8f",*arch)!=struct.pack("<8f",*archived):raise ValueError("SVF init differs")
            ah=sha256();eh=sha256();matches=0;source_matches=0;peak=0.;max_diff=0.
            for i in range(STEPS):
                x=signal(kind,i)
                measured=call(TICK,x)
                arch=update(x,arch,"archived");src=update(x,src,"source")
                if not all(math.isfinite(v)for v in (*measured,*arch,*src)):raise ValueError("Non-finite finite-probe trajectory")
                aa=struct.pack("<8f",*measured);ee=struct.pack("<8f",*arch)
                ah.update(aa);eh.update(ee);matches+=aa==ee
                source_matches+=aa==struct.pack("<8f",*src)
                max_diff=max(max_diff,max(abs(a-b)for a,b in zip(measured,src)))
                peak=max(peak,max(abs(v)for v in measured[:5]))
            rows.append({"frequency_argument":freq,"q_argument":quality,"signal":kind,"frames":STEPS,
                         "archived_init":archived,"exact_frames":matches,"archive_trace_sha256":ah.hexdigest(),"reference_trace_sha256":eh.hexdigest(),
                         "nonfused_source_formula_exact_frames":source_matches,"max_state_difference_counts":max_diff,"peak_archived_signal_state_counts":peak})
    return rows,maximum

def measure(directory):
    d=pinned(directory);elf=d["ROOM_2024.elf"]
    if elf!=d["Debug-ROOM_2024.elf"]:raise ValueError("Duplicate archive differs")
    rows,maximum=evaluate(elf)
    if (rows,maximum)!=evaluate(elf):raise ValueError("Archive SVF replay differs")
    return {"scope":"ROOM_archived_Cortex_M4_SVF_init_and_finite_recurrence",
            "ELF_sha256":sha256(elf).hexdigest(),"emulator":"Unicorn 2.1.4 Cortex-M4","rows":rows,
            "frames":sum(r["frames"]for r in rows),"exact_frames":sum(r["exact_frames"]for r in rows),
            "nonfused_formula_exact_frames":sum(r["nonfused_source_formula_exact_frames"]for r in rows),
            "peak_archived_signal_state_counts":max(r["peak_archived_signal_state_counts"]for r in rows),
            "max_instructions":maximum,"source_host_executed":False,"stability_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
