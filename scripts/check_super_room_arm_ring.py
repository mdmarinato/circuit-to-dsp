"""Bounded original ROOM shared delay initialization and ring-index cycle."""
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

INIT=0x0800032c
TICK=0x08000310
RETURN=0x0800fff0
BUFFER=0x20000000
STATE=0x20009000
STACK=0x2000fff0
N=15000
STARTS=((0,0),(14999,14999),(5000,4999),(14999,0))

def evaluate(elf):
    import unicorn as u
    from unicorn import arm_const as a
    if u.__version__!="2.1.4":raise ValueError("Unreviewed emulator")
    _,img=load_payload(elf)
    uc=u.Uc(u.UC_ARCH_ARM,u.UC_MODE_THUMB|u.UC_MODE_MCLASS);uc.ctl_set_cpu_model(a.UC_CPU_ARM_CORTEX_M4)
    uc.mem_map(0x08000000,0x10000,u.UC_PROT_ALL);uc.mem_write(0x08000000,img);uc.mem_protect(0x08000000,0x10000,u.UC_PROT_READ|u.UC_PROT_EXEC)
    uc.mem_map(BUFFER,0x8000,u.UC_PROT_READ|u.UC_PROT_WRITE)
    uc.mem_map(STATE,0x1000,u.UC_PROT_READ|u.UC_PROT_WRITE)
    buf=bytes((i*37+101)%256 for i in range(N*2))
    uc.mem_write(BUFFER,buf)
    count=0;maximum=0;entry=INIT;writes=[]
    def code(uc,addr,size,_):
        nonlocal count
        if not entry<=addr or addr+size>entry+(18 if entry==INIT else 26):raise ValueError("Unexpected ring code")
        count+=1
    def write(uc,access,addr,size,val,_):
        expected={(STATE,4),(STATE+4,2),(STATE+12,4),(STATE+16,4)} if entry==INIT else {(STATE+6,2),(STATE+8,2)}
        if (addr,size)not in expected:raise ValueError("Unexpected ring write")
        writes.append((addr,size))
    uc.hook_add(u.UC_HOOK_CODE,code);uc.hook_add(u.UC_HOOK_MEM_WRITE,write)
    def call(addr):
        nonlocal count,maximum,entry
        entry=addr;count=0;writes.clear()
        uc.reg_write(a.UC_ARM_REG_SP,STACK);uc.reg_write(a.UC_ARM_REG_LR,RETURN|1);uc.reg_write(a.UC_ARM_REG_R0,STATE)
        uc.reg_write(a.UC_ARM_REG_R1,BUFFER);uc.reg_write(a.UC_ARM_REG_R2,N)
        uc.emu_start(addr|1,RETURN,count=80)
        if uc.reg_read(a.UC_ARM_REG_PC)!=RETURN or uc.reg_read(a.UC_ARM_REG_SP)!=STACK or not 0<count<80:raise ValueError("Ring function did not return")
        maximum=max(maximum,count)
    rows=[]
    for write_index,index in STARTS:
        initial=struct.pack("<IHhh2xff",0,0,write_index,index,9.,1.)
        uc.mem_write(STATE,initial);call(INIT)
        after=struct.unpack("<IHhh2xff",uc.mem_read(STATE,20))
        init_expected=(BUFFER,N,write_index,index,32.,0.)
        if after!=init_expected or set(writes)!={(STATE,4),(STATE+4,2),(STATE+12,4),(STATE+16,4)}:raise ValueError("Unexpected ring initialization")
        start=index;ah=sha256();eh=sha256();matches=0;wraps=0
        for _ in range(N):
            call(TICK)
            actual=struct.unpack("<hh",uc.mem_read(STATE+6,4))
            wanted=(index,(index-1)%N)
            wraps+=wanted[1]>index;index=wanted[1]
            arow=struct.pack("<hh",*actual);erow=struct.pack("<hh",*wanted)
            ah.update(arow);eh.update(erow);matches+=arow==erow
        if index!=start or uc.mem_read(BUFFER,len(buf))!=buf:raise ValueError("Ring reference or buffer changed")
        rows.append({"initial_write":write_index,"initial_index":start,"init_fields":after,
                     "init_preserves_write_and_index":True,"frames":N,"exact_frames":matches,"wraps":wraps,
                     "archive_trace_sha256":ah.hexdigest(),"reference_trace_sha256":eh.hexdigest(),"buffer_unchanged":True})
    return rows,maximum

def measure(directory):
    d=pinned(directory);elf=d["ROOM_2024.elf"]
    if elf!=d["Debug-ROOM_2024.elf"]:raise ValueError("Duplicate archive differs")
    rows,maximum=evaluate(elf)
    if (rows,maximum)!=evaluate(elf):raise ValueError("Ring replay differs")
    return {"scope":"ROOM_archived_Cortex_M4_shared_delay_init_and_tick",
            "ELF_sha256":sha256(elf).hexdigest(),"rows":rows,"frames":sum(r["frames"]for r in rows),
            "exact_frames":sum(r["exact_frames"]for r in rows),"wraps":sum(r["wraps"]for r in rows),
            "max_instructions":maximum,"actual_clock_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
