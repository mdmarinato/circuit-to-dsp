"""ROOM exact authored clock, ADC resolution and archived LFO literal."""
import argparse
import json
import re
import struct
import sys
from fractions import Fraction
from hashlib import sha1,sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_super_room_intake import pinned,ASSETS
from scripts.check_super_chorus_archive import load_payload
from scripts.check_super_chorus_signal_host import f,bits

EXTRA={'lfo.c': {'git_blob_sha1': '1b4fb13e0d5322a1ff1d3091445eba853e12076d',
           'path': 'Production Modules/ROOM/firmware/Reverb/Core/Lib/lfo.c',
           'sha256': 'dff97a865066fad3af91ef54644fa2c9bab20923bce034533de3f9c0382a23cb'},
 'lfo.h': {'git_blob_sha1': '6e003f9ac61dab8b594e2d6b823f4b9a3dc7ce63',
           'path': 'Production Modules/ROOM/firmware/Reverb/Core/Lib/include/lfo.h',
           'sha256': '0b3e93b1b53c86198ec9c88c9854eae79cc5748efab3e100be3628c7bd1ae357'}}
def number(pattern,text):
    matches=re.findall(pattern,text,re.M)
    if len(matches)!=1:raise ValueError("Missing or ambiguous original constant")
    return int(matches[0])

def measure(directory):
    d=pinned(directory)
    for n,v in EXTRA.items():
        path=Path(directory)/n
        if path.is_symlink()or not path.is_file():raise ValueError("Missing exact source")
        raw=path.read_bytes()
        if sha256(raw).hexdigest()!=v["sha256"]or sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()!=v["git_blob_sha1"]:
            raise ValueError("Original ROOM LFO source differs")
        d[n]=raw
    main=d["main.c"].decode();timer=d["tim.c"].decode();ioc=dict(line.split("=",1)for line in d["Reverb.ioc"].decode().splitlines()if "="in line)
    hsi=number(r"#\s*define\s+HSI_VALUE\s+\((\d+)UL\)",d["stm32g4xx_hal_conf.h"].decode())
    m=number(r"\.PLLM\s*=\s*RCC_PLLM_DIV(\d+)\s*;",main);n=number(r"\.PLLN\s*=\s*(\d+)\s*;",main);r=number(r"\.PLLR\s*=\s*RCC_PLLR_DIV(\d+)\s*;",main)
    for stmt in ("RCC_SYSCLKSOURCE_PLLCLK","RCC_PLLSOURCE_HSI","AHBCLKDivider = RCC_SYSCLK_DIV1","APB1CLKDivider = RCC_HCLK_DIV1"):
        if stmt not in main:raise ValueError("Original clock selectors differ")
    clock=Fraction(hsi*n,m*r)
    if clock!=int(ioc["RCC.APB1TimFreq_Value"])or clock!=int(ioc["RCC.SYSCLKFreq_VALUE"]):raise ValueError("Original source IOC clock mismatch")
    timers={}
    for k in (2,3):
        p=number(rf"htim{k}\.Init\.Prescaler\s*=\s*(\d+)\s*;",timer)
        arr=number(rf"htim{k}\.Init\.Period\s*=\s*(\d+)\s*;",timer)
        if str(arr)!=ioc[f"TIM{k}.PeriodNoDither"]or f"htim{k}.Init.CounterMode = TIM_COUNTERMODE_UP"not in timer:raise ValueError("Original timer config differs")
        freq=clock/((p+1)*(arr+1));timers[str(k)]={"prescaler":p,"arr":arr,"nominal_update_rate_hz":str(freq),"nominal_update_rate_hz_decimal":float(freq)}
    hdr=d["main.h"].decode();fs=number(r"^#define\s+SAMPLE_RATE\s+(\d+)\.0f",hdr)
    smooth=number(r"^#define\s+DYN_SMOOTH_SAMPLE_RATE\s+(\d+)\.0f",d["dynamic_smooth.h"].decode())
    c=re.findall(r"^#define\s+PHINC_SCALE\s+(\d+\.\d+)f",hdr,re.M)
    if len(c)!=1 or "phase_increment = PHINC_SCALE * _frequency"not in d["lfo.c"].decode():raise ValueError("Original LFO timing declaration differs")
    _,img=load_payload(d["ROOM_2024.elf"]);coefficient=struct.unpack_from("<f",img,0x308)[0]
    if bits(coefficient)!=bits(f(float(c[0]))):raise ValueError("Archive LFO coefficient differs")
    adc=d["adc.c"].decode();irq=d["stm32g4xx_it.c"].decode()
    if "hadc1.Init.Resolution = ADC_RESOLUTION_10B"not in adc or "hadc2.Init.Resolution = ADC_RESOLUTION_12B"not in adc or ioc["ADC1.Resolution"]!="ADC_RESOLUTION_10B":
        raise ValueError("Original ADC resolution differs")
    if "sandbox_tick(ADC2_raw_data - 2047) + 2047"not in irq or "control_tick(&params, 0)"not in irq:
        raise ValueError("Original IRQ control/code centering differs")
    freq=Fraction(timers["2"]["nominal_update_rate_hz"])
    return {"scope":"ROOM_original_source_and_IOC_nominal_clock_ADC_and_archived_LFO_literal",
            "source_sha256":{k:ASSETS[k]["sha256"]for k in ("main.c","main.h","tim.c","Reverb.ioc","stm32g4xx_hal_conf.h","stm32g4xx_it.c","adc.c","dynamic_smooth.h","ROOM_2024.elf")},
            "additional_exact_assets":EXTRA,"nominal_HSI_Hz":hsi,"PLL_M_N_R":[m,n,r],"nominal_timer_clock_hz":str(clock),"timers":timers,
            "declared_sample_rate_hz":fs,"declared_smoother_rate_hz":smooth,
            "source_LFO_phase_increment_coefficient":c[0],"archived_LFO_coefficient_binary32":coefficient,
            "conditional_LFO_parameter_ratio":float(freq*Fraction(coefficient)/(2**32)),
            "ADC1_control_bits":10,"ADC2_signal_bits":12,"source_ADC_and_DAC_center_counts":2047,
            "conditional_15000_sample_buffer_duration_s":float(Fraction(15000)/freq),
            "actual_clock_and_interrupt_latency_measured":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
