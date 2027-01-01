"""Replay bounded archived ROOM control and filter coefficient updates."""
import argparse
import json
import struct
import sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_super_room_intake import pinned
from scripts.check_super_chorus_archive import load_payload
from scripts.check_super_room_elf_tables import initializer
from scripts.check_super_chorus_signal_host import f,bits

ENTRY=0x08000970
END=0x08000a58
SETTER=0x0800029c
RETURN=0x0800fff0
PARAM=0x20009000
STACK=0x2000fff0
GLOBALS=(0x20000258,0x20000210,0x2000020c,0x20000208,0x20000324,0x200002dc)
PROFILES=((0,0,0,0),(1020,1020,1023,1021),(1023,1023,1023,1023),(1021,1022,0,1022),
          (1,17,500,512),(512,512,1020,1020),(1022,1020,1021,1023),(0,1020,20,1),(1000,999,1000,900))
STEPS=(1,2,16,64,256,1024)

def reference(table,profile,steps):
    hp,lp,fb,size=profile
    idx=int(f(size*f(.9)))+102
    a,b,c,d=0.,0.,0.,0.
    rows=[]
    for step in range(1,max(steps)+1):
        a=f(f(table[hp]-a)*f(.03)+a)
        b=f(f(table[lp]*f(1.05)-b)*f(.03)+b)
        c=f(f(fb*f(-1/1024)-c)*f(.03)+c)
        d=f(f(table[idx]-d)*f(.001)+d)
        b=min(b,f(.9999))
        if step in steps:rows.append((a,b,c,d,f(a*f(.7)),b))
    return rows

def arm_host(elf):
    import unicorn as u
    from unicorn import arm_const as a
    if u.__version__!="2.1.4":raise ValueError("Unreviewed emulator version")
    _,img=load_payload(elf)
    uc=u.Uc(u.UC_ARCH_ARM,u.UC_MODE_THUMB|u.UC_MODE_MCLASS);uc.ctl_set_cpu_model(a.UC_CPU_ARM_CORTEX_M4)
    uc.mem_map(0x08000000,0x10000,u.UC_PROT_ALL);uc.mem_write(0x08000000,img);uc.mem_protect(0x08000000,0x10000,u.UC_PROT_READ|u.UC_PROT_EXEC)
    uc.mem_map(0x20000000,0x10000,u.UC_PROT_READ|u.UC_PROT_WRITE)
    uc.reg_write(a.UC_ARM_REG_C1_C0_2,0xf<<20);uc.reg_write(a.UC_ARM_REG_FPEXC,0x40000000)
    count=0;maximum=0;out=[];writes=[]
    def code(uc,addr,size,_):
        nonlocal count
        if not (ENTRY<=addr and addr+size<=END or SETTER<=addr and addr+size<=SETTER+6):
            raise ValueError("Unexpected executed code")
        count+=1
    def write(uc,access,addr,size,val,_):
        if size!=4 or not (addr in GLOBALS or STACK-16<=addr<STACK):
            raise ValueError("Unexpected control write")
        writes.append(addr)
    uc.hook_add(u.UC_HOOK_CODE,code);uc.hook_add(u.UC_HOOK_MEM_WRITE,write)
    for profile in PROFILES:
        for addr in GLOBALS:uc.mem_write(addr,b"\0"*4)
        uc.mem_write(PARAM,struct.pack("<4H",*profile))
        for step in range(1,max(STEPS)+1):
            count=0;writes.clear()
            uc.reg_write(a.UC_ARM_REG_SP,STACK);uc.reg_write(a.UC_ARM_REG_LR,RETURN|1)
            uc.reg_write(a.UC_ARM_REG_FPSCR,0);uc.reg_write(a.UC_ARM_REG_R0,PARAM)
            uc.emu_start(ENTRY|1,RETURN,count=200)
            if uc.reg_read(a.UC_ARM_REG_PC)!=RETURN or uc.reg_read(a.UC_ARM_REG_SP)!=STACK or not 0<count<200:
                raise ValueError("Control function did not safely return")
            if not set(GLOBALS)<=set(writes):raise ValueError("Missing control or filter coefficient store")
            maximum=max(maximum,count)
            if step in STEPS:out.append(tuple(struct.unpack("<f",uc.mem_read(addr,4))[0]for addr in GLOBALS))
    return out,maximum

def measure(directory):
    d=pinned(directory);elf=d["ROOM_2024.elf"]
    if elf!=d["Debug-ROOM_2024.elf"]:raise ValueError("Duplicate archive differs")
    t=struct.unpack("<1024f",initializer(d["float_expo_table.c"].decode(),"float_expo_table","f")[0])
    actual,maximum=arm_host(elf)
    if (actual,maximum)!=arm_host(elf):raise ValueError("Archive replay differs")
    expected=[v for p in PROFILES for v in reference(t,p,STEPS)]
    rows=[]
    for (p,step),a,e in zip(((p,step)for p in PROFILES for step in STEPS),actual,expected):
        rows.append({"profile":p,"step":step,"archive":a,"reference":e,"exact":[bits(x)==bits(y)for x,y in zip(a,e)]})
    return {"scope":"ROOM_archived_Cortex_M4_control_and_filter_coefficient_updates",
            "ELF_sha256":sha256(elf).hexdigest(),"emulator":"Unicorn 2.1.4 Cortex-M4","fields":["hp","lp","feedback","size","highpass_a","lowpass_a"],
            "profiles":len(PROFILES),"updates_per_profile":max(STEPS),"observations":len(rows)*len(GLOBALS),
            "exact":sum(sum(r["exact"])for r in rows),"clamped_lp_observations":sum(r["archive"][1]==f(.9999)for r in rows),
            "max_instructions":maximum,"rows":rows,"whole_ELF_main_or_peripherals_executed":False,
            "source_to_binary_reproducibility_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
