"""Execute only archived ELF lerp_int16 on a bounded Cortex-M4 CPU emulator."""
import argparse
import json
import struct
import sys
from hashlib import sha256
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_super_chorus_intake import pinned
from scripts.check_super_chorus_archive import load_payload,exact,listing_rows
from scripts.check_super_chorus_interpolation import positions,oracle,LENGTH,host

ENTRY=0x080023e0
END=0x08002466
RETURN=0x08002ffc
BUFFER=0x20000000
STACK=0x20010000
VERSION="2.1.4"

def evaluate(data,points):
    import unicorn as u
    from unicorn import arm_const as a
    if u.__version__!=VERSION:raise ValueError("Unreviewed emulator version")
    headers,image=load_payload(data)
    code=image[0x2000:0x3000]
    if len(code)!=4096:raise ValueError("Truncated code page")
    uc=u.Uc(u.UC_ARCH_ARM,u.UC_MODE_THUMB|u.UC_MODE_MCLASS)
    uc.ctl_set_cpu_model(a.UC_CPU_ARM_CORTEX_M4)
    uc.mem_map(0x08002000,0x1000,u.UC_PROT_ALL);uc.mem_write(0x08002000,code)
    uc.mem_protect(0x08002000,0x1000,u.UC_PROT_READ|u.UC_PROT_EXEC)
    vals=[(i*257+79)%4095-2047 for i in range(LENGTH)]
    raw=struct.pack("<"+"h"*LENGTH,*vals)
    uc.mem_map(BUFFER,0x8000,u.UC_PROT_READ|u.UC_PROT_WRITE);uc.mem_write(BUFFER,raw)
    uc.mem_protect(BUFFER,0x8000,u.UC_PROT_READ)
    uc.mem_map(STACK,0x1000,u.UC_PROT_READ|u.UC_PROT_WRITE)
    uc.reg_write(a.UC_ARM_REG_C1_C0_2,0xf<<20)
    uc.reg_write(a.UC_ARM_REG_FPEXC,0x40000000)
    count=0
    def guard(uc,address,size,_):
        nonlocal count
        if not ENTRY<=address<END or address+size>END:
            raise ValueError("Unexpected instruction outside archived function")
        count+=1
    uc.hook_add(u.UC_HOOK_CODE,guard)
    result=[]
    for pos in points:
        if not -LENGTH<=pos<LENGTH:raise ValueError("Invalid bounded fixture")
        count=0
        uc.reg_write(a.UC_ARM_REG_FPSCR,0)
        uc.reg_write(a.UC_ARM_REG_SP,STACK+0xff0);uc.reg_write(a.UC_ARM_REG_LR,RETURN|1)
        uc.reg_write(a.UC_ARM_REG_R0,BUFFER);uc.reg_write(a.UC_ARM_REG_R1,LENGTH)
        uc.reg_write(a.UC_ARM_REG_S0,struct.unpack("<I",struct.pack("<f",pos))[0])
        uc.emu_start(ENTRY|1,RETURN,count=200)
        if uc.reg_read(a.UC_ARM_REG_PC)!=RETURN or uc.reg_read(a.UC_ARM_REG_SP)!=STACK+0xff0 or not 0<count<200:
            raise ValueError("Function did not return safely under strict limit")
        out=struct.unpack("<f",struct.pack("<I",uc.reg_read(a.UC_ARM_REG_S0)))[0]
        result.append((out,count))
    if uc.mem_read(BUFFER,len(raw))!=raw:raise ValueError("Input buffer mutated")
    return result

def measure(directory):
    f=pinned(directory);d=exact(directory);elf=f["CHORUS_2024.elf"]
    if d["chorus_G431.elf"]!=elf:raise ValueError("Original duplicate ELF differs")
    _,image=load_payload(elf);listing_rows(d["chorus_G431.list"],image)
    p=positions();values=evaluate(elf,p)
    host_raw,host_values=host(f,p)
    if values!=evaluate(elf,p):raise ValueError("Emulator replay differs")
    rows=[{"position":q,"ELF_output":a,"cyclic_expected":oracle(q),"error":abs(a-oracle(q)),"instructions":n}for q,(a,n)in zip(p,values)]
    for row,v in zip(rows,host_values):row["source_host_output"]=v
    bad=[r for r in rows if r["error"]!=0]
    return {"scope":"CHORUS_original_ELF_Isolated_Cortex_M4_lerp_int16_actual_CPU_emulation",
            "archived_ELF_sha256":sha256(elf).hexdigest(),"emulator":"Unicorn","emulator_version":VERSION,
            "cpu_model":"Cortex-M4","entry_address":ENTRY,"end_address_exclusive":END,"max_instruction_budget":200,
            "rows":rows,"source_host_trace_sha256":sha256(host_raw).hexdigest(),
            "source_host_matches":sum(r["ELF_output"]==r["source_host_output"]for r in rows),"cyclic_matches":len(rows)-len(bad),"cyclic_refusals":len(bad),
            "worst_error_sample_counts":max(r["error"]for r in rows),
            "all_refused_last_to_first_interval":all(r["position"]%LENGTH>LENGTH-1 for r in bad),
            "max_instructions_observed":max(r["instructions"]for r in rows),"exact_repeat":True,
            "whole_ELF_main_executed":False,"physical_MCU_or_peripherals_executed":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
