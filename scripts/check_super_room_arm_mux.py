"""Archived ROOM ADC1 callback bounded synthetic MMIO and array boundary."""
import argparse
import json
import struct
import sys
from hashlib import sha1,sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_super_room_intake import pinned,ASSETS
from scripts.check_super_chorus_archive import load_payload

ARRAY=0x2000018c
RAW=0x20000128
MUX=0x20000214
HANDLE=0x20009000
ADC1=0x50000000
ADC2=0x50000100
RETURN=0x0800fff0
ENTRY=0x080008fc
GPIO=(0x48000400,0x48000000,0x48000000)
PIN=(1,128,64)

def evaluate(data,samples,initial_mux):
    import unicorn as u
    from unicorn import arm_const as a
    if u.__version__!="2.1.4":raise ValueError("Unreviewed emulator")
    headers,image=load_payload(data)
    uc=u.Uc(u.UC_ARCH_ARM,u.UC_MODE_THUMB|u.UC_MODE_MCLASS);uc.ctl_set_cpu_model(a.UC_CPU_ARM_CORTEX_M4)
    uc.mem_map(0x08000000,0x10000,u.UC_PROT_ALL);uc.mem_write(0x08000000,image[:headers[0]["file_bytes"]])
    uc.mem_protect(0x08000000,0x10000,u.UC_PROT_READ|u.UC_PROT_EXEC)
    uc.mem_map(0x20000000,0x10000,u.UC_PROT_READ|u.UC_PROT_WRITE)
    # This is a synthetic register page: writes are observed, not device I/O.
    uc.mem_map(0x48000000,0x1000,u.UC_PROT_READ|u.UC_PROT_WRITE)
    writes=[]
    def code(uc,addr,size,_):
        if not (ENTRY<=addr<0x0800095c or 0x08002138<=addr<0x08002142):raise ValueError("Unexpected callback code")
    def write(uc,access,addr,size,val,_):
        if addr>=0x48000000:
            if size!=4 or addr not in {x+off for x in GPIO for off in (24,40)}:raise ValueError("Unexpected synthetic GPIO write")
        elif not (ARRAY<=addr<ARRAY+8 or addr==MUX or 0x2000ff00<=addr<0x20010000):
            raise ValueError("Unexpected callback memory write")
        writes.append((addr,size,val))
    uc.hook_add(u.UC_HOOK_CODE,code);uc.hook_add(u.UC_HOOK_MEM_WRITE,write)
    rows=[]
    uc.mem_write(MUX,bytes([initial_mux]))
    uc.mem_write(ARRAY-2,b"\x69\x96"+b"\0"*8+b"\x96\x69")
    for i,sample in enumerate(samples):
        uc.mem_write(HANDLE,struct.pack("<I",ADC1))
        uc.mem_write(RAW,struct.pack("<H",sample))
        before=uc.mem_read(MUX,1)[0];writes.clear()
        uc.reg_write(a.UC_ARM_REG_SP,0x2000fff0);uc.reg_write(a.UC_ARM_REG_LR,RETURN|1);uc.reg_write(a.UC_ARM_REG_R0,HANDLE)
        uc.emu_start(ENTRY|1,RETURN,count=200)
        if uc.reg_read(a.UC_ARM_REG_PC)!=RETURN:raise ValueError("Callback did not return")
        after=uc.mem_read(MUX,1)[0]
        stores=[(addr,val)for addr,size,val in writes if size==2 and ARRAY<=addr<ARRAY+8]
        gpio=[(addr,val)for addr,size,val in writes if addr>=0x48000000]
        target=(before+1)if before<3 else 0
        if after!=target or stores!=[(ARRAY+2*before,sample)]:raise ValueError("Original callback sequence differs")
        want=[(base+(24 if target>>bit&1 else 40),pin)for bit,(base,pin)in enumerate(zip(GPIO,PIN))]
        if gpio!=want:raise ValueError("Original synthetic GPIO address selection differs")
        rows.append({"callback_index":i,"input_raw":sample,"mux_before":before,"mux_after":after,"store_address":stores[0][0],
                     "array_in_bounds":before<4,"synthetic_GPIO_writes":gpio,"channel_data_after":struct.unpack("<4H",uc.mem_read(ARRAY,8))})
    if uc.mem_read(ARRAY-2,2)!=b"\x69\x96" or uc.mem_read(ARRAY+8,2)!=b"\x96\x69":raise ValueError("Array canary changed")
    # Actual ADC2 argument must not write to the ADC1 array or GPIO page.
    uc.mem_write(HANDLE,struct.pack("<I",ADC2));writes.clear()
    uc.reg_write(a.UC_ARM_REG_SP,0x2000fff0);uc.reg_write(a.UC_ARM_REG_LR,RETURN|1);uc.reg_write(a.UC_ARM_REG_R0,HANDLE)
    uc.emu_start(ENTRY|1,RETURN,count=200)
    if writes or uc.reg_read(a.UC_ARM_REG_PC)!=RETURN:raise ValueError("Non-ADC1 callback side effects")
    return rows

def measure(directory):
    f=pinned(directory);elf=f["ROOM_2024.elf"]
    if elf!=f["Debug-ROOM_2024.elf"]:raise ValueError("Duplicate archive differs")
    adc=f["adc.h"]
    if b"#define NUM_ADC1_CHANNELS 4"not in adc or b"ADC1_channel_data[NUM_ADC1_CHANNELS]"not in adc:
        raise ValueError("Original array declaration differs")
    if b"ADC1_channel_data[mux_channel++] = ADC1_raw_data;"not in f["main.c"]or b"if (mux_channel > (NUM_ADC1_CHANNELS-1))"not in f["main.c"]:
        raise ValueError("Source wrap condition differs")
    samples=[(173+i*137)%1024 for i in range(24)]
    rows=[{"initial_mux":start,"callbacks":evaluate(elf,samples,start)}for start in range(4)]
    if rows!=[{"initial_mux":start,"callbacks":evaluate(elf,samples,start)}for start in range(4)]:
        raise ValueError("Archived callback repeat differs")
    return {"scope":"ROOM_archived_ADC1_callback_synthetic_GPIO_and_array_boundary",
            "ELF_sha256":sha256(elf).hexdigest(),"source_sha256":{n:ASSETS[n]["sha256"]for n in ("adc.h","main.c","main.h","gpio.c")},
            "rows":rows,"callback_count":sum(len(r["callbacks"])for r in rows),
            "declared_array_elements":4,"declared_array_start":ARRAY,"declared_array_bytes":8,
            "out_of_bounds_array_stores":sum(not q["array_in_bounds"]for r in rows for q in r["callbacks"]),
            "mux_cycle_length_observed":4,"non_ADC1_side_effects":False,"array_canaries_unchanged":True,
            "actual_GPIO_analog_switch_settling_or_hardware_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
