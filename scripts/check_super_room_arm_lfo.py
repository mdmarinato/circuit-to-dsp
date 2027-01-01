"""Isolated archived ROOM LFO phase, lookup, output and return value replay."""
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
from scripts.check_super_room_clock import EXTRA

ENTRY=0x080002b4
END=0x08000306
RETURN=0x0800fff0
STATE=0x20009000
STACK=0x2000fff0
PROFILES=((2.2,1,0),(1.1,1,0),(5.4,1,0),(4.1,1,0),(2.2,1,0xffffff00),
          (5.4,-1,0xffff0000),(4.1,1023,0xbfffffff),(0.,0,0xc0000000))
STEPS=2048

def reference(table,phase,frequency,mod):
    inc=int(f(f(80531.140625)*f(frequency)))
    phase=(phase+inc)&0xffffffff
    raw=table[((phase>>22)+mod)&1023]
    out=f((raw-512)/512)
    # Archived unsigned conversion saturates -1 to zero; source conversion
    # from exactly -1 to uint32_t is outside the representable C range.
    return raw,out,inc,phase,max(0,int(out))

def evaluate(elf,table):
    import unicorn as u
    from unicorn import arm_const as a
    if u.__version__!="2.1.4":raise ValueError("Unreviewed emulator")
    _,img=load_payload(elf)
    if bits(struct.unpack_from("<f",img,0x308)[0])!=bits(80531.140625):
        raise ValueError("Archive LFO literal differs")
    uc=u.Uc(u.UC_ARCH_ARM,u.UC_MODE_THUMB|u.UC_MODE_MCLASS);uc.ctl_set_cpu_model(a.UC_CPU_ARM_CORTEX_M4)
    uc.mem_map(0x08000000,0x10000,u.UC_PROT_ALL);uc.mem_write(0x08000000,img);uc.mem_protect(0x08000000,0x10000,u.UC_PROT_READ|u.UC_PROT_EXEC)
    uc.mem_map(0x20000000,0x10000,u.UC_PROT_READ|u.UC_PROT_WRITE)
    uc.reg_write(a.UC_ARM_REG_C1_C0_2,0xf<<20);uc.reg_write(a.UC_ARM_REG_FPEXC,0x40000000)
    count=0;maximum=0;results=[]
    def code(uc,addr,size,_):
        nonlocal count
        if not ENTRY<=addr or addr+size>END:raise ValueError("Unexpected LFO code")
        count+=1
    def write(uc,access,addr,size,val,_):
        if (addr,size)not in ((STATE,2),(STATE+4,4),(STATE+8,4),(STATE+12,4),(STACK-4,4)):
            raise ValueError("Unexpected LFO write")
    uc.hook_add(u.UC_HOOK_CODE,code);uc.hook_add(u.UC_HOOK_MEM_WRITE,write)
    for frequency,mod,phase in PROFILES:
        initial=phase
        uc.mem_write(STATE,struct.pack("<H2xfII",0,0.,0,phase))
        h=sha256();expected_h=sha256();wraps=0;minus_one=0;matches=0;probes=[]
        for step in range(1,STEPS+1):
            count=0
            uc.reg_write(a.UC_ARM_REG_SP,STACK);uc.reg_write(a.UC_ARM_REG_LR,RETURN|1)
            uc.reg_write(a.UC_ARM_REG_FPSCR,0);uc.reg_write(a.UC_ARM_REG_R0,STATE)
            uc.reg_write(a.UC_ARM_REG_R1,mod&0xffffffff)
            uc.reg_write(a.UC_ARM_REG_S0,struct.unpack("<I",bits(frequency))[0])
            uc.emu_start(ENTRY|1,RETURN,count=100)
            if uc.reg_read(a.UC_ARM_REG_PC)!=RETURN or uc.reg_read(a.UC_ARM_REG_SP)!=STACK or not 0<count<100:
                raise ValueError("LFO function did not return")
            maximum=max(maximum,count)
            raw,out,inc,index=struct.unpack("<H2xfII",uc.mem_read(STATE,16))
            actual=(raw,out,inc,index,uc.reg_read(a.UC_ARM_REG_R0))
            desired=reference(table,phase,frequency,mod)
            wraps+=desired[3]<phase;phase=desired[3];minus_one+=desired[1]==-1.
            aa=struct.pack("<HfIII",*actual);ee=struct.pack("<HfIII",*desired)
            matches+=aa==ee;h.update(aa);expected_h.update(ee)
            if step in (1,2,32,256,1024,STEPS):probes.append({"step":step,"archive":actual,"reference":desired})
        results.append({"frequency":frequency,"modulation":mod,"initial_phase":initial,"frames":STEPS,
                        "exact_frames":matches,"phase_wraps":wraps,"source_return_conversion_out_of_range_frames":minus_one,
                        "archive_trace_sha256":h.hexdigest(),"reference_trace_sha256":expected_h.hexdigest(),"probes":probes})
    return results,maximum

def measure(directory):
    d=pinned(directory);elf=d["ROOM_2024.elf"]
    if elf!=d["Debug-ROOM_2024.elf"]:raise ValueError("Duplicate archive differs")
    for n,v in EXTRA.items():
        raw=(Path(directory)/n).read_bytes()
        if sha256(raw).hexdigest()!=v["sha256"]:raise ValueError("Original LFO source differs")
    table=struct.unpack("<1024H",initializer(d["big_sine_wave.h"].decode(),"sine_10b","H")[0])
    rows,maximum=evaluate(elf,table)
    if (rows,maximum)!=evaluate(elf,table):raise ValueError("LFO archive replay differs")
    return {"scope":"ROOM_archived_Cortex_M4_LFO_state_lookup_and_unsigned_return",
            "ELF_sha256":sha256(elf).hexdigest(),"emulator":"Unicorn 2.1.4 Cortex-M4","rows":rows,
            "frames":len(rows)*STEPS,"exact_frames":sum(r["exact_frames"]for r in rows),
            "phase_wraps":sum(r["phase_wraps"]for r in rows),"source_return_conversion_out_of_range_frames":sum(r["source_return_conversion_out_of_range_frames"]for r in rows),
            "max_instructions":maximum,"original_source_negative_one_cast_executed":False,
            "actual_clock_or_analogue_LFO_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
