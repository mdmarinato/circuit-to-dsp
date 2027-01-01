"""Actual archived ROOM TIM2 ISR, sandbox and DAC writer on synthetic pages."""
import argparse
import json
import struct
import sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_super_room_intake import pinned
from scripts.check_super_room_arm_init import machine,ENTRY as INIT,RETURN,STACK,RING,MGR,TIMES
from scripts.check_super_room_arm_signal import Reference,HP,LP,LFO,FB,MAX,SMOOTH,SIZE,FBP,N
from scripts.check_super_room_elf_tables import initializer
from scripts.check_super_chorus_signal_host import f,bits

ISR=0x08000c10
TIM=0x40000000
DAC=0x50000800
DWT=0xe0001000
HTIM=0x2000792c
HDAC=0x200001f4
ADC=0x2000012a
START=0x200078bc
END=0x200078dc
DELTA=0x200078c4
SANDBOX=0x200078b4
FRAMES=4096

def evaluate(elf,table):
    import unicorn as u
    from unicorn import arm_const as a
    uc=machine(elf);times=struct.unpack("<7f",uc.mem_read(TIMES,28))
    uc.reg_write(a.UC_ARM_REG_SP,STACK);uc.reg_write(a.UC_ARM_REG_LR,RETURN|1);uc.reg_write(a.UC_ARM_REG_FPSCR,0)
    uc.emu_start(INIT|1,RETURN,count=500)
    if uc.reg_read(a.UC_ARM_REG_PC)!=RETURN:raise ValueError("Init did not return")
    for addr,val in ((SIZE,.5),(FBP,-.25),(HP+24,.1),(LP+24,.3)):uc.mem_write(addr,bits(val))
    ref=Reference(table,times,.5,-.25,.1,.3)
    for base in (TIM,DAC&~0xfff,DWT):uc.mem_map(base,0x1000,u.UC_PROT_READ|u.UC_PROT_WRITE)
    for addr,val in ((HDAC,DAC),(HTIM,TIM)):uc.mem_write(addr,struct.pack("<I",val))
    ranges=((ISR,0x08000c7c),(0x08003100,0x08003254),(0x080002b4,0x08000306),
            (0x08000310,0x0800032a),(0x08003020,0x080030fa),(0x08000264,0x0800029a),
            (0x080002a4,0x080002aa),(0x080002ac,0x080002b2),(0x08001ac0,0x08001af0))
    count=0;maxi=0;mmio=[];ringwrites=[];active=0;pass_count=0;code_exact=0;state_exact=0
    receipt_hash=sha256();expected_hash=sha256();min_code=4096;max_code=-1;initial_start=0
    def code(uc,addr,n,_):
        nonlocal count
        if not any(l<=addr and addr+n<=h for l,h in ranges):raise ValueError("Unexpected ISR execution")
        count+=1
    def write(uc,access,addr,n,val,_):
        if addr in (TIM+16,DAC+8):
            if n!=4:raise ValueError("Incorrect MMIO width")
            mmio.append((addr,val&0xffffffff))
        elif RING<=addr<RING+N*2:
            if n!=2 or (addr-RING)%2:raise ValueError("Unexpected ring store")
            ringwrites.append(((addr-RING)//2,val&0xffff))
        elif STACK-160<=addr<STACK:pass
        elif n==4 and addr in {FB,MAX,SMOOTH,START,END,DELTA,SANDBOX}:pass
        elif n==2 and addr in {MGR+6,MGR+8}:pass
        elif any((n==2 and addr==LFO+16*k) or (n==4 and addr in {LFO+16*k+j for j in (4,8,12)})for k in range(4)):pass
        elif n==4 and any(addr in {base+j for j in (0,4,8,12,16)}for base in (HP,LP)):pass
        else:raise ValueError(f"Unexpected ISR write {addr:x}")
    uc.hook_add(u.UC_HOOK_CODE,code);uc.hook_add(u.UC_HOOK_MEM_WRITE,write)
    for i in range(FRAMES):
        flag=i&1;enable=(i>>1)&1;raw=(i*197)%4096
        cycle=(0xfffff000+i*1701)&0xffffffff
        for addr,val in ((TIM+16,flag),(TIM+12,enable),(DWT+4,cycle)):uc.mem_write(addr,struct.pack("<I",val))
        uc.mem_write(ADC,struct.pack("<H",raw))
        mmio.clear();ringwrites.clear();count=0
        uc.reg_write(a.UC_ARM_REG_SP,STACK);uc.reg_write(a.UC_ARM_REG_LR,RETURN|1);uc.reg_write(a.UC_ARM_REG_FPSCR,0)
        uc.emu_start(ISR|1,RETURN,count=2000)
        if uc.reg_read(a.UC_ARM_REG_PC)!=RETURN or uc.reg_read(a.UC_ARM_REG_SP)!=STACK or not 0<count<2000:
            raise ValueError("Timer handler did not return")
        maxi=max(maxi,count)
        got=tuple(struct.unpack("<I",uc.mem_read(addr,4))[0]for addr in (START,END,DELTA))
        timing_ok=got==(cycle,cycle,(cycle-initial_start)&0xffffffff)
        initial_start=cycle
        if flag and enable:
            active+=1
            want=ref.tick(float(raw-2047),0.)
            code_value=int(f(want+2047.))
            expected=[(TIM+16,0xfffffffe),(DAC+8,code_value)]
            ok=mmio==expected;code_exact+=ok
            vals=[struct.unpack("<f",uc.mem_read(addr,4))[0]for addr in (FB,MAX,SMOOTH)]
            record=struct.pack("<4f",want,*vals)+bytes(uc.mem_read(MGR+6,4))+bytes(uc.mem_read(HP,32))+bytes(uc.mem_read(LP,32))+bytes(uc.mem_read(LFO,64))+b"".join(struct.pack("<HH",*w)for w in ringwrites)
            state_ok=record==ref.record(want) and struct.unpack("<I",uc.mem_read(SANDBOX,4))[0]==0
            state_exact+=state_ok
            if not 0<=code_value<=4094:raise ValueError("Outside authored clamp and center")
            min_code=min(min_code,code_value);max_code=max(max_code,code_value)
        else:
            expected=[];ok=not mmio;state_ok=not ringwrites
        pass_count+=timing_ok and ok and state_ok
        receipt_hash.update(struct.pack("<I",len(mmio))+b"".join(struct.pack("<II",*r)for r in mmio))
        expected_hash.update(struct.pack("<I",len(expected))+b"".join(struct.pack("<II",*r)for r in expected))
    actual_ring=bytes(uc.mem_read(RING,N*2));expected_ring=struct.pack("<15000h",*ref.ring)
    return {"callbacks":FRAMES,"active_callbacks":active,"inactive_callbacks":FRAMES-active,"exact_callbacks":pass_count,"exact_DAC_codes":code_exact,
            "exact_active_sandbox_state_frames":state_exact,"MMIO_trace_sha256":receipt_hash.hexdigest(),"reference_MMIO_trace_sha256":expected_hash.hexdigest(),
            "final_ring_exact":actual_ring==expected_ring,"observed_DAC_code_bounds":[min_code,max_code],"max_instructions":maxi}

def measure(directory):
    d=pinned(directory);elf=d["ROOM_2024.elf"]
    if elf!=d["Debug-ROOM_2024.elf"]:raise ValueError("Duplicate archive differs")
    table=struct.unpack("<1024H",initializer(d["big_sine_wave.h"].decode(),"sine_10b","H")[0])
    r=evaluate(elf,table)
    if r!=evaluate(elf,table):raise ValueError("ISR replay differs")
    return {"scope":"ROOM_archived_TIM2_ISR_sandbox_DAC_writer_synthetic_register_pages","ELF_sha256":sha256(elf).hexdigest(),**r,
            "actual_timer_DWT_ADC_DAC_hardware_executed":False,"actual_realtime_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
