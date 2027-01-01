"""Execute archived TIM3 handler with bounded synthetic timer registers and ADC snapshots."""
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
from scripts.check_super_chorus_elf_tables import initializer
from scripts.check_super_chorus_signal_host import f,bits

ENTRY=0x080026e4
END=0x08002754
CONTROL=0x08001fc0
CONTROL_END=0x08002096
RETURN=0x0800fff0
ARRAY=0x2000007c
HANDLE=0x2000798c
LFO=0x200075cc
TIM3=0x40000400  # synthetic address assigned to the archived handle
TIM1=0x40012c00  # literal in archived handler
GLOBALS=(0x20007660,0x2000765c,0x200075f8,0x200075ec)
SNAPSHOTS=((0,0,1900,0,0),(4095,4095,1900,4095,4095),(2048,2000,0,1024,4000),
           (4080,500,4095,4087,0),(4084,2047,2000,4083,321))
LFO_VALUES=(0.,1.5,4095.75,14911.228515625)

def expected_params(values):
    amount,delay,cv,rate,feedback=values
    return (delay>>2,cv,amount>>2,rate>>2,feedback>>2)

def evaluate(elf,frames):
    import unicorn as u
    from unicorn import arm_const as a
    if u.__version__!="2.1.4":raise ValueError("Unreviewed emulator")
    headers,img=load_payload(elf)
    uc=u.Uc(u.UC_ARCH_ARM,u.UC_MODE_THUMB|u.UC_MODE_MCLASS);uc.ctl_set_cpu_model(a.UC_CPU_ARM_CORTEX_M4)
    uc.mem_map(0x08000000,0x10000,u.UC_PROT_ALL);uc.mem_write(0x08000000,img[:headers[0]["file_bytes"]])
    uc.mem_protect(0x08000000,0x10000,u.UC_PROT_READ|u.UC_PROT_EXEC)
    uc.mem_map(0x20000000,0x10000,u.UC_PROT_READ|u.UC_PROT_WRITE)
    uc.mem_map(0x40000000,0x1000,u.UC_PROT_READ|u.UC_PROT_WRITE);uc.mem_map(TIM1,0x1000,u.UC_PROT_READ|u.UC_PROT_WRITE)
    uc.reg_write(a.UC_ARM_REG_C1_C0_2,0xf<<20);uc.reg_write(a.UC_ARM_REG_FPEXC,0x40000000)
    uc.mem_write(HANDLE,struct.pack("<I",TIM3))
    events=[];writes=[]
    def code(uc,addr,size,_):
        if not (ENTRY<=addr<END or CONTROL<=addr<CONTROL_END):raise ValueError("Unexpected handler instruction")
        if addr==CONTROL:
            events.append(struct.unpack("<5H",uc.mem_read(uc.reg_read(a.UC_ARM_REG_R0),10)))
    def write(uc,access,addr,size,val,_):
        if addr>=0x40000000:
            if size!=4 or addr not in (TIM3+16,TIM1+52):raise ValueError("Unexpected synthetic timer write")
        elif addr not in GLOBALS and not 0x2000ff00<=addr<0x20010000:raise ValueError("Unexpected handler memory write")
        writes.append((addr,size,val))
    uc.hook_add(u.UC_HOOK_CODE,code);uc.hook_add(u.UC_HOOK_MEM_WRITE,write)
    rows=[]
    for v,sr,dier,lfo in frames:
        for addr in GLOBALS:uc.mem_write(addr,b"\0"*4)
        uc.mem_write(ARRAY,struct.pack("<5H",*v));uc.mem_write(LFO,bits(lfo))
        uc.mem_write(TIM3+16,struct.pack("<I",sr));uc.mem_write(TIM3+12,struct.pack("<I",dier));uc.mem_write(TIM1+52,struct.pack("<I",0xdeadbeef))
        events.clear();writes.clear()
        uc.reg_write(a.UC_ARM_REG_SP,0x2000fff0);uc.reg_write(a.UC_ARM_REG_LR,RETURN|1);uc.reg_write(a.UC_ARM_REG_FPSCR,0)
        uc.emu_start(ENTRY|1,RETURN,count=500)
        if uc.reg_read(a.UC_ARM_REG_PC)!=RETURN or uc.reg_read(a.UC_ARM_REG_SP)!=0x2000fff0:raise ValueError("Handler failed to return")
        timer_writes=[(addr,val)for addr,size,val in writes if addr>=0x40000000]
        run=bool(sr&1 and dier&1);params=expected_params(v)
        if events!=([params]if run else []):raise ValueError("Unexpected ADC parameter extraction")
        wanted=[(TIM3+16,0xfffffffe),(TIM1+52,int(f(lfo))&0xffff)]if run else []
        if timer_writes!=wanted:raise ValueError("Unexpected synthetic register writes")
        controls=tuple(struct.unpack("<f",uc.mem_read(addr,4))[0]for addr in GLOBALS)
        rows.append({"raw_ADC_snapshot":v,"synthetic_SR":sr,"synthetic_DIER":dier,"synthetic_previous_LFO_output":lfo,
                     "control_called":run,"captured_params":events.copy(),"synthetic_register_writes":timer_writes,
                     "control_globals_after_one_update":controls})
    return rows

def measure(directory):
    fdata=pinned(directory);e=exact(directory);elf=fdata["CHORUS_2024.elf"]
    if elf!=e["chorus_G431.elf"]:raise ValueError("Original duplicate ELF differs")
    if b"htim1.Init.Period = 4096;"not in fdata["tim.c"]:raise ValueError("Original authored TIM1 ARR differs")
    frames=[(v,sr,dier,lfo)for v in SNAPSHOTS for sr in (0,1)for dier in (0,1)for lfo in LFO_VALUES]
    rows=evaluate(elf,frames)
    if rows!=evaluate(elf,frames):raise ValueError("Archived ISR replay differs")
    table=struct.unpack("<1024f",initializer(fdata["float_expo_table.c"].decode(),"float_expo_table","f",1024)[0])
    matches=0
    for row in rows:
        if row["control_called"]:
            d,cv,m,r,g=row["captured_params"][0]
            v=(f(table[r]*75),f(table[m]*14999),f(g/1024),f(min(1023,max(0,d+(cv-1900)*.75))/1024))
            expected=tuple(f(x*y)for x,y in zip(v,(f(.03),f(.03),f(.03),f(.01))))
        else:expected=(0.,)*4
        row["independent_expected_control_globals"]=expected
        row["exact_control_match"]=all(bits(a)==bits(b)for a,b in zip(row["control_globals_after_one_update"],expected))
        matches+=int(row["exact_control_match"])
    return {"scope":"CHORUS_archived_TIM3_handler_synthetic_flag_ADC_and_PWM_register_boundary",
            "ELF_sha256":sha256(elf).hexdigest(),"rows":rows,"cases":len(rows),"exact_control_matches":matches,
            "active_handler_cases":sum(r["control_called"]for r in rows),"inactive_handler_cases":sum(not r["control_called"]for r in rows),
            "CCR1_writes_above_authored_TIM1_ARR_4096":sum(r["control_called"]and r["synthetic_register_writes"][-1][1]>4096 for r in rows),
            "synthetic_only_no_actual_TIM_SR_clear_or_PWM_semantics_qualified":True,
            "prior_ADC_array_refusals_and_source_vs_ELF_discrepancies_retained":True,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
