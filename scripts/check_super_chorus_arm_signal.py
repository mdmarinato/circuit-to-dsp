"""Isolated archived ELF init/control/audio functions versus unmodified source host."""
import argparse
import json
import math
import struct
import sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_super_chorus_intake import pinned
from scripts.check_super_chorus_archive import exact,load_payload
from scripts.check_super_chorus_signal_host import host,stimulus,PROFILES,FRAMES,bits

RETURN=0x0800fff0
PARAM=0x20009000
TEXT=(0x080001d8,0x08006530)
DSP_FUNCTIONS=((0x08001dd8,0x08001fc0),(0x08001fc0,0x08002096),
               (0x08001d90,0x08001dc6),(0x08001dc8,0x08001dce),(0x08001dd0,0x08001dd6),
               (0x080022fc,0x08002358),(0x080023e0,0x08002466))

def evaluate(data,profile,x):
    import unicorn as u
    from unicorn import arm_const as a
    if u.__version__!="2.1.4":raise ValueError("Unreviewed emulator version")
    headers,image=load_payload(data)
    uc=u.Uc(u.UC_ARCH_ARM,u.UC_MODE_THUMB|u.UC_MODE_MCLASS);uc.ctl_set_cpu_model(a.UC_CPU_ARM_CORTEX_M4)
    uc.mem_map(0x08000000,0x10000,u.UC_PROT_ALL)
    uc.mem_write(0x08000000,image[:headers[0]["file_bytes"]])
    uc.mem_protect(0x08000000,0x10000,u.UC_PROT_READ|u.UC_PROT_EXEC)
    uc.mem_map(0x20000000,0x10000,u.UC_PROT_READ|u.UC_PROT_WRITE)
    data_section=headers[1]
    start=data_section["file_offset"];n=data_section["file_bytes"]
    uc.mem_write(data_section["virtual_address"],data[start:start+n])
    uc.reg_write(a.UC_ARM_REG_C1_C0_2,0xf<<20);uc.reg_write(a.UC_ARM_REG_FPEXC,0x40000000)
    phase="init"
    blocks=0;max_blocks=0
    def guard(uc,addr,size,_):
        nonlocal blocks
        allowed=(TEXT,)if phase=="init"else DSP_FUNCTIONS
        if not any(lo<=addr<hi for lo,hi in allowed):raise ValueError(f"Unexpected {phase} block at {addr:#x}")
        blocks+=1
    uc.hook_add(u.UC_HOOK_BLOCK,guard)
    def call(addr,budget,*,s0=None,r0=None):
        nonlocal blocks,max_blocks
        blocks=0
        uc.reg_write(a.UC_ARM_REG_SP,0x2000fff0);uc.reg_write(a.UC_ARM_REG_LR,RETURN|1);uc.reg_write(a.UC_ARM_REG_FPSCR,0)
        if r0 is not None:uc.reg_write(a.UC_ARM_REG_R0,r0)
        if s0 is not None:uc.reg_write(a.UC_ARM_REG_S0,struct.unpack("<I",bits(s0))[0])
        uc.emu_start(addr|1,RETURN,count=budget)
        if uc.reg_read(a.UC_ARM_REG_PC)!=RETURN or uc.reg_read(a.UC_ARM_REG_SP)!=0x2000fff0 or not blocks:
            raise ValueError("Bounded DSP function did not return")
        max_blocks=max(max_blocks,blocks)
        return struct.unpack("<f",struct.pack("<I",uc.reg_read(a.UC_ARM_REG_S0)))[0]
    ff=lambda address:struct.unpack("<f",uc.mem_read(address,4))[0]
    call(0x080020c8,10000);phase="DSP"
    init={"dynamic_smooth_g0":ff(0x2000766c),"HP_a":ff(0x2000761c+24),"LP_a":ff(0x2000763c+24)}
    uc.mem_write(PARAM,struct.pack("<5H",*profile));rows=[]
    for i,(v,tick)in enumerate(x):
        if tick:call(0x08001fc0,200,r0=PARAM)
        out=call(0x08001dd8,2000,s0=float(v))
        idx=struct.unpack("<H",uc.mem_read(0x200075c4,2))[0]
        ph=struct.unpack("<I",uc.mem_read(0x200075cc+16,4))[0]
        if idx!=(i+1)%15000 or not -2047<=out<=2047 or not math.isfinite(out):raise ValueError("Unexpected bounded output/index")
        stored=struct.unpack("<h",uc.mem_read(0x20000094+2*idx,2))[0]
        rows.append((out,idx,ph,ff(0x2000008c),ff(0x200075f0),ff(0x200075f4),stored,ff(0x20000090)))
    return init,rows,max_blocks

def measure(directory):
    files=pinned(directory);e=exact(directory);elf=files["CHORUS_2024.elf"]
    if elf!=e["chorus_G431.elf"]:raise ValueError("Original duplicate ELF differs")
    x=stimulus();rows=[]
    for p in PROFILES:
        init,a,maxb=evaluate(elf,p,x)
        if (init,a,maxb)!=evaluate(elf,p,x):raise ValueError("Archived DSP replay changed")
        raw,b=host(files,p,x)
        exact_counts=[0]*8;max_errors=[0.]*8
        for aa,bb in zip(a,b):
            for i,(v,w)in enumerate(zip(aa,bb)):
                if not math.isfinite(v):raise ValueError("Nonfinite archived DSP value")
                eq=v==w if i in (1,2,6) else bits(v)==bits(w)
                exact_counts[i]+=int(eq);max_errors[i]=max(max_errors[i],abs(v-w))
        trace=b"".join(struct.pack("<fHIfffhf",*r)for r in a)
        rows.append({"profile":p,"frames":len(x),"ELF_initial_state":init,"ELF_trace_sha256":sha256(trace).hexdigest(),
                     "source_trace_sha256":sha256(raw).hexdigest(),"exact_source_vs_ELF_by_probe":exact_counts,
                     "max_abs_source_vs_ELF_by_probe":max_errors,"exact_all_probes":all(k==len(x)for k in exact_counts),
                     "ELF_phase_changes":len({r[2]for r in a})>1,"ELF_index_wraps":sum(r[1]==0 for r in a),"max_blocks_observed":maxb})
    return {"scope":"CHORUS_archived_isolated_pure_DSP_ELF_execution_vs_original_source_host",
            "ELF_sha256":sha256(elf).hexdigest(),"emulator":"Unicorn 2.1.4 Cortex-M4",
            "frames_per_profile":FRAMES,"scalar_comparisons":len(rows)*FRAMES*8,
            "rows":rows,"source_ELF_exact_profiles":sum(r["exact_all_probes"]for r in rows),
            "source_ELF_exact_scalars":sum(sum(r["exact_source_vs_ELF_by_probe"])for r in rows),
            "source_ELF_refused_scalars":sum(FRAMES*8-sum(r["exact_source_vs_ELF_by_probe"])for r in rows),
            "whole_ELF_main_or_peripherals_executed":False,"source_to_binary_reproducibility_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
