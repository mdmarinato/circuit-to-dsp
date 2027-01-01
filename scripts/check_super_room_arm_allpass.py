"""Isolated archived ROOM allpass function versus independent fused boundary oracle."""
import argparse
import itertools
import json
import struct
import sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_super_room_intake import pinned
from scripts.check_super_chorus_archive import load_payload
from scripts.check_super_chorus_signal_host import f,bits

ENTRY=0x08003020
END=0x080030fa
RETURN=0x08003ffc
BUFFER=0x20000000
STATE=0x20009000
STACK=0x20010000
N=15000
DELAYS=(7.13,6.451,32.1,24.88,42.,128.4,164.)
WRITES=(0,4999,14998,14999)
MODS=(.125,.25,.5,.875,1.)
INPUTS=(-500.,0.,700.)
FEEDBACK=.5

def buf(i):return (i*193+83)%4095-2047

def reference(write,delay,signal,mod):
    step=f(f(delay)*32);frac=f(step*f(mod))
    if frac<0 or frac>N:return {"output":0.,"next_write":write,"stored":buf(write),"guard_refused":True}
    j=(write+int(frac))%N;k=int(f(write+step))%N
    part=f(frac-int(frac));delayed=f((buf((j+1)%N)-buf(j))*part+buf(j))
    v=f(f(signal)-delayed*f(FEEDBACK))
    out=f(v*f(FEEDBACK)+delayed)
    return {"output":out,"next_write":k,"stored":int(v),"guard_refused":False}

def evaluate(data,cases):
    import unicorn as u
    from unicorn import arm_const as a
    if u.__version__!="2.1.4":raise ValueError("Unreviewed emulator")
    headers,img=load_payload(data)
    uc=u.Uc(u.UC_ARCH_ARM,u.UC_MODE_THUMB|u.UC_MODE_MCLASS);uc.ctl_set_cpu_model(a.UC_CPU_ARM_CORTEX_M4)
    uc.mem_map(0x08003000,0x1000,u.UC_PROT_ALL);uc.mem_write(0x08003000,img[0x3000:0x4000])
    uc.mem_protect(0x08003000,0x1000,u.UC_PROT_READ|u.UC_PROT_EXEC)
    uc.mem_map(BUFFER,0x8000,u.UC_PROT_READ|u.UC_PROT_WRITE)
    uc.mem_map(STATE,0x1000,u.UC_PROT_READ|u.UC_PROT_WRITE);uc.mem_map(STACK,0x1000,u.UC_PROT_READ|u.UC_PROT_WRITE)
    uc.reg_write(a.UC_ARM_REG_C1_C0_2,0xf<<20);uc.reg_write(a.UC_ARM_REG_FPEXC,0x40000000)
    packed=struct.pack("<15000h",*(buf(i)for i in range(N)))
    writes=[];count=0
    def code(uc,addr,size,_):
        nonlocal count
        if not ENTRY<=addr<END:raise ValueError("Unexpected archive code")
        count+=1
    def write(uc,access,addr,size,val,_):
        if addr<BUFFER+0x8000:
            if size!=2 or not BUFFER<=addr<BUFFER+N*2:raise ValueError("Unexpected ring memory write")
        elif addr==STATE+6:
            if size!=2:raise ValueError("Unexpected state write")
        elif not STACK<=addr<STACK+0x1000:raise ValueError("Unexpected memory write")
        writes.append((addr,size,val))
    uc.hook_add(u.UC_HOOK_CODE,code);uc.hook_add(u.UC_HOOK_MEM_WRITE,write)
    rows=[]
    for wr,d,s,m in cases:
        uc.mem_write(BUFFER,packed);uc.mem_write(STATE,struct.pack("<IHhh2xff",BUFFER,N,wr,wr,32.,0.))
        uc.reg_write(a.UC_ARM_REG_SP,STACK+0xff0);uc.reg_write(a.UC_ARM_REG_LR,RETURN|1)
        uc.reg_write(a.UC_ARM_REG_FPSCR,0);uc.reg_write(a.UC_ARM_REG_R0,STATE)
        for reg,v in zip((a.UC_ARM_REG_S0,a.UC_ARM_REG_S1,a.UC_ARM_REG_S2,a.UC_ARM_REG_S3),(d,s,FEEDBACK,m)):
            uc.reg_write(reg,struct.unpack("<I",bits(v))[0])
        count=0;writes.clear();uc.emu_start(ENTRY|1,RETURN,count=300)
        if uc.reg_read(a.UC_ARM_REG_PC)!=RETURN or uc.reg_read(a.UC_ARM_REG_SP)!=STACK+0xff0 or not 0<count<300:raise ValueError("Bounded function did not return")
        v=struct.unpack("<f",struct.pack("<I",uc.reg_read(a.UC_ARM_REG_S0)))[0]
        nxt=struct.unpack("<h",uc.mem_read(STATE+6,2))[0]
        stored=struct.unpack("<h",uc.mem_read(BUFFER+2*wr,2))[0]
        ringwrites=[(addr,size,val)for addr,size,val in writes if BUFFER<=addr<BUFFER+0x8000]
        wanted=reference(wr,d,s,m)
        if wanted["guard_refused"]:
            if ringwrites or nxt!=wr:raise ValueError("Archive guard produced a write")
        elif len(ringwrites)!=1 or ringwrites[0][0]!=BUFFER+2*wr:raise ValueError("Unexpected ring write")
        rows.append({"write_before":wr,"delay_ms":d,"input":s,"modulation":m,"actual_output":v,"actual_next_write":nxt,"actual_stored":stored,
                     "expected":wanted,"instruction_count":count,
                     "exact":bits(v)==bits(wanted["output"]) and nxt==wanted["next_write"] and stored==wanted["stored"]})
    return rows

def measure(directory):
    fdata=pinned(directory);elf=fdata["ROOM_2024.elf"]
    if fdata["Debug-ROOM_2024.elf"]!=elf:raise ValueError("Original duplicate ELF differs")
    if b"#define SAMPLE_RATE"not in fdata["main.h"]or b"32000.0f"not in fdata["main.h"]:raise ValueError("Original ms scale differs")
    cases=list(itertools.product(WRITES,DELAYS,INPUTS,MODS))
    cases+= [(0,164.,0.,-0.25),(14999,164.,700.,3.),(0,500.,0.,1.),(14999,500.,-500.,1.)]
    rows=evaluate(elf,cases)
    if rows!=evaluate(elf,cases):raise ValueError("Archived allpass replay differs")
    return {"scope":"ROOM_archived_shared_modulated_allpass_isolated_Cortex_M4_emulation",
            "ELF_sha256":sha256(elf).hexdigest(),"emulator":"Unicorn 2.1.4 Cortex-M4","source_scope_modulation_fractions_hypothetical":True,
            "rows":rows,"cases":len(rows),"exact_matches":sum(r["exact"]for r in rows),
            "guard_refusals":sum(r["expected"]["guard_refused"]for r in rows),"max_instructions_observed":max(r["instruction_count"]for r in rows),
            "whole_ELF_main_or_peripherals_executed":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
