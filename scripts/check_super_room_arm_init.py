"""Archived ROOM sandbox initialization and original total-delay guard."""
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
from scripts.check_super_room_arm_svf import init_coefficients
from scripts.check_super_chorus_signal_host import f

ENTRY=0x08000a90
END=0x08000b50
GUARD=0x08000b4e
RETURN=0x0800fff0
STACK=0x2000fff0
RING=0x20000380
MGR=0x2000032c
TIMES=0x20000000
TOTAL=0x2000029c
FILTERS=((0x20000360,8000.,.707),(0x2000025c,20.,.707),(0x200002c4,2500.,.8),(0x2000030c,250.,.8),
         (0x20000340,30000.,.7),(0x200002e8,30000.,.7),(0x2000027c,8000.,.8))
PROFILES=(("original",None),("equal_guard",(0.,0.,0.,0.,0.,0.,468.75)),("above_guard",(0.,0.,0.,0.,0.,0.,469.)))

def machine(elf):
    import unicorn as u
    from unicorn import arm_const as a
    if u.__version__!="2.1.4":raise ValueError("Unreviewed emulator")
    headers,img=load_payload(elf)
    uc=u.Uc(u.UC_ARCH_ARM,u.UC_MODE_THUMB|u.UC_MODE_MCLASS);uc.ctl_set_cpu_model(a.UC_CPU_ARM_CORTEX_M4)
    uc.mem_map(0x08000000,0x10000,u.UC_PROT_ALL);uc.mem_write(0x08000000,img);uc.mem_protect(0x08000000,0x10000,u.UC_PROT_READ|u.UC_PROT_EXEC)
    uc.mem_map(0x20000000,0x10000,u.UC_PROT_READ|u.UC_PROT_WRITE)
    h=headers[1];uc.mem_write(h["virtual_address"],elf[h["file_offset"]:h["file_offset"]+h["file_bytes"]])
    uc.reg_write(a.UC_ARM_REG_C1_C0_2,0xf<<20);uc.reg_write(a.UC_ARM_REG_FPEXC,0x40000000)
    return uc

def evaluate(elf,profile):
    import unicorn as u
    from unicorn import arm_const as a
    name,forced=profile
    uc=machine(elf)
    if forced is not None:uc.mem_write(TIMES,struct.pack("<7f",*forced))
    times=struct.unpack("<7f",uc.mem_read(TIMES,28))
    total=0.
    for v in times:total=f(total+v)
    count=0;guard_hits=0;writes=[]
    def code(uc,addr,size,_):
        nonlocal count,guard_hits
        if not (ENTRY<=addr and addr+size<=END or 0x08000218<=addr and addr+size<=0x0800025c or 0x0800032c<=addr and addr+size<=0x0800033e):raise ValueError("Unexpected sandbox init code")
        count+=1
        if addr==GUARD:guard_hits+=1
    def write(uc,access,addr,size,val,_):
        allowed={(MGR,4),(MGR+4,2),(MGR+12,4),(MGR+16,4),(TOTAL,4)}
        allowed|={(p+k,4)for p,_,_ in FILTERS for k in (20,24,28)}
        if (addr,size)not in allowed and not STACK-8<=addr<STACK:raise ValueError("Unexpected sandbox init write")
        writes.append((addr,size))
    uc.hook_add(u.UC_HOOK_CODE,code);uc.hook_add(u.UC_HOOK_MEM_WRITE,write)
    uc.reg_write(a.UC_ARM_REG_SP,STACK);uc.reg_write(a.UC_ARM_REG_LR,RETURN|1);uc.reg_write(a.UC_ARM_REG_FPSCR,0)
    uc.emu_start(ENTRY|1,RETURN,count=500)
    expected_guard=total>468.75
    actual_guard=uc.reg_read(a.UC_ARM_REG_PC)==GUARD and guard_hits>0 and count==500
    returned=uc.reg_read(a.UC_ARM_REG_PC)==RETURN and uc.reg_read(a.UC_ARM_REG_SP)==STACK
    if expected_guard!=actual_guard or returned==actual_guard:raise ValueError("Unexpected init guard result")
    manager=struct.unpack("<IHhh2xff",uc.mem_read(MGR,20))
    got_total=struct.unpack("<f",uc.mem_read(TOTAL,4))[0]
    states=[struct.unpack("<8f",uc.mem_read(p,32))for p,_,_ in FILTERS]
    want=[(0.,)*5+init_coefficients(freq,q,"archived")for _,freq,q in FILTERS]
    if manager!=(RING,15000,0,0,32.,0.)or got_total!=total or states!=want:raise ValueError("Archived init state differs")
    if any(uc.mem_read(RING,30000)):raise ValueError("Init ring changed")
    return {"profile":name,"forced_RAM_delay_values":forced is not None,"delays_ms":times,"total_ms":got_total,
            "expected_guard":expected_guard,"guard_observed":actual_guard,"returned":returned,"instructions":count,
            "delay_manager":manager,"filter_states":states,"filter_state_exact":True,"ring_unchanged":True}

def measure(directory):
    d=pinned(directory);elf=d["ROOM_2024.elf"]
    if elf!=d["Debug-ROOM_2024.elf"]:raise ValueError("Duplicate archive differs")
    rows=[evaluate(elf,p)for p in PROFILES]
    if rows!=[evaluate(elf,p)for p in PROFILES]:raise ValueError("Init replay differs")
    return {"scope":"ROOM_archived_Cortex_M4_sandbox_init_and_total_delay_guard",
            "ELF_sha256":sha256(elf).hexdigest(),"rows":rows,"guard_limit_ms":468.75,
            "exact_profiles":len(rows),"whole_firmware_booted":False,"peripherals_executed":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
