"""Actual archived ADC1 callback bounded MMIO record, not GPIO electrical behavior."""
import argparse
import json
import struct
import sys
from hashlib import sha1,sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_super_chorus_intake import pinned
from scripts.check_super_chorus_archive import load_payload,exact

EXTRA={'adc.h': {'git_blob_sha1': '7794a817af3c6a76a09f045dc817c36a83c2157e',
           'path': 'Production Modules/CHORUS/firmware/chorus_G431/Core/Inc/adc.h',
           'sha256': 'f60c83b5dfc914126fa7a1bf6b6b61f194c740592e36c95f95d1492e1314c2c7'},
 'gpio.c': {'git_blob_sha1': 'e494c39c1f5db9ce4a08aebf94951cffb9db3ffd',
            'path': 'Production Modules/CHORUS/firmware/chorus_G431/Core/Src/gpio.c',
            'sha256': '21885a474fe71b03b9bf0d71289f4a29146053ae4efa928f9bf7d00882c3209c'}}
ARRAY=0x2000007c
RAW=0x20000086
MUX=0x20007668
HANDLE=0x20009000
ADC1=0x50000000
ADC2=0x50000100
RETURN=0x0800fff0
ENTRY=0x0800255c
GPIO=(0x48000400,0x48000000,0x48000000)
PIN=(1,128,64)

def evaluate(data,samples):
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
        if not (ENTRY<=addr<0x080025bc or 0x08003d4c<=addr<0x08003d56):raise ValueError("Unexpected callback code")
    def write(uc,access,addr,size,val,_):
        if addr>=0x48000000:
            if size!=4 or addr not in {x+off for x in GPIO for off in (24,40)}:raise ValueError("Unexpected synthetic GPIO write")
        elif not (ARRAY<=addr<=RAW or addr==MUX or 0x2000ff00<=addr<0x20010000):
            raise ValueError("Unexpected callback memory write")
        writes.append((addr,size,val))
    uc.hook_add(u.UC_HOOK_CODE,code);uc.hook_add(u.UC_HOOK_MEM_WRITE,write)
    rows=[]
    for i,sample in enumerate(samples):
        uc.mem_write(HANDLE,struct.pack("<I",ADC1))
        uc.mem_write(RAW,struct.pack("<H",sample))
        before=uc.mem_read(MUX,1)[0];writes.clear()
        uc.reg_write(a.UC_ARM_REG_SP,0x2000fff0);uc.reg_write(a.UC_ARM_REG_LR,RETURN|1);uc.reg_write(a.UC_ARM_REG_R0,HANDLE)
        uc.emu_start(ENTRY|1,RETURN,count=200)
        if uc.reg_read(a.UC_ARM_REG_PC)!=RETURN:raise ValueError("Callback did not return")
        after=uc.mem_read(MUX,1)[0]
        stores=[(addr,val)for addr,size,val in writes if size==2 and ARRAY<=addr<=RAW]
        gpio=[(addr,val)for addr,size,val in writes if addr>=0x48000000]
        target=(before+1)if before<5 else 0
        if after!=target or stores!=[(ARRAY+2*before,sample)]:raise ValueError("Original callback sequence differs")
        want=[(base+(24 if target>>bit&1 else 40),pin)for bit,(base,pin)in enumerate(zip(GPIO,PIN))]
        if gpio!=want:raise ValueError("Original synthetic GPIO address selection differs")
        rows.append({"callback_index":i,"input_raw":sample,"mux_before":before,"mux_after":after,"store_address":stores[0][0],
                     "array_in_bounds":before<5,"synthetic_GPIO_writes":gpio,"channel_data_after":struct.unpack("<5H",uc.mem_read(ARRAY,10))})
    # Actual ADC2 argument must not write to the ADC1 array or GPIO page.
    uc.mem_write(HANDLE,struct.pack("<I",ADC2));writes.clear()
    uc.reg_write(a.UC_ARM_REG_SP,0x2000fff0);uc.reg_write(a.UC_ARM_REG_LR,RETURN|1);uc.reg_write(a.UC_ARM_REG_R0,HANDLE)
    uc.emu_start(ENTRY|1,RETURN,count=200)
    if writes or uc.reg_read(a.UC_ARM_REG_PC)!=RETURN:raise ValueError("Non-ADC1 callback side effects")
    return rows

def measure(directory):
    f=pinned(directory);e=exact(directory);elf=f["CHORUS_2024.elf"]
    if elf!=e["chorus_G431.elf"]:raise ValueError("Original duplicate ELF differs")
    for key,asset in EXTRA.items():
        p=Path(directory)/key
        if p.is_symlink()or not p.is_file():raise ValueError("Missing original source")
        data=p.read_bytes()
        if sha256(data).hexdigest()!=asset["sha256"]or sha1(f"blob {len(data)}\0".encode()+data).hexdigest()!=asset["git_blob_sha1"]:
            raise ValueError("Original source differs")
    adc=(Path(directory)/"adc.h").read_bytes()
    if b"#define NUM_ADC1_CHANNELS 5"not in adc or b"ADC1_channel_data[NUM_ADC1_CHANNELS]"not in adc:
        raise ValueError("Original array declaration differs")
    if b"ADC1_channel_data[mux_channel++] = ADC1_raw_data;"not in f["main.c"]or b"if (mux_channel > NUM_ADC1_CHANNELS)"not in f["main.c"]:
        raise ValueError("Source wrap condition differs")
    samples=[(173+i*137)%4096 for i in range(24)]
    rows=evaluate(elf,samples)
    if rows!=evaluate(elf,samples):raise ValueError("Archived callback repeat differs")
    return {"scope":"CHORUS_archived_ADC1_callback_synthetic_GPIO_and_array_boundary",
            "additional_exact_assets":EXTRA,"ELF_sha256":sha256(elf).hexdigest(),"rows":rows,"callback_count":len(rows),
            "declared_array_elements":5,"declared_array_start":ARRAY,"declared_array_bytes":10,"adjacent_raw_address":RAW,
            "out_of_bounds_array_stores":sum(not r["array_in_bounds"]for r in rows),
            "mux_cycle_length_observed":6,"non_ADC1_side_effects":False,
            "actual_GPIO_analog_switch_settling_or_hardware_qualified":False,
            "source_undefined_array_access_retained":True,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
