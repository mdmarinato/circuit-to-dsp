"""Original source timing constants and declared sample-rate discrepancy, no hardware measurement."""
import argparse
import json
import re
import sys
from fractions import Fraction
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_super_chorus_intake import pinned,ASSETS

def number(pattern,text):
    m=re.findall(pattern,text)
    if len(m)!=1:raise ValueError("Missing or ambiguous original timing constant")
    return int(m[0])

def timing(s):
    main=s["main.c"].decode();timer=s["tim.c"].decode();ioc=s["chorus_G431.ioc"].decode()
    hal=s["stm32g4xx_hal_conf.h"].decode();irq=s["stm32g4xx_it.c"].decode()
    hsi=number(r"#\s*define\s+HSI_VALUE\s+\((\d+)UL\)",hal)
    pllm=number(r"\.PLLM\s*=\s*RCC_PLLM_DIV(\d+)\s*;",main)
    plln=number(r"\.PLLN\s*=\s*(\d+)\s*;",main)
    pllr=number(r"\.PLLR\s*=\s*RCC_PLLR_DIV(\d+)\s*;",main)
    for stmt in ("RCC_SYSCLKSOURCE_PLLCLK","RCC_PLLSOURCE_HSI","AHBCLKDivider = RCC_SYSCLK_DIV1","APB1CLKDivider = RCC_HCLK_DIV1"):
        if stmt not in main:raise ValueError("Original source clock selectors differ")
    clock=Fraction(hsi*plln,pllm*pllr)
    # IOC is line-based, independent from the C clock expression.
    values=dict(line.split("=",1)for line in ioc.splitlines()if "="in line)
    if clock!=int(values["RCC.APB1TimFreq_Value"])or clock!=int(values["RCC.SYSCLKFreq_VALUE"]):
        raise ValueError("Source/IOC clock disagreement")
    result={}
    for n in (2,3):
        p=number(rf"htim{n}\.Init\.Prescaler\s*=\s*(\d+)\s*;",timer)
        arr=number(rf"htim{n}\.Init\.Period\s*=\s*(\d+)\s*;",timer)
        if str(arr)!=values[f"TIM{n}.PeriodNoDither"]:raise ValueError("Source/IOC timer period differs")
        if f"htim{n}.Init.CounterMode = TIM_COUNTERMODE_UP"not in timer:raise ValueError("Unsupported count mode")
        rate=clock/((p+1)*(arr+1))
        result[str(n)]={"prescaler":p,"auto_reload":arr,"nominal_ticks_per_event":(p+1)*(arr+1),"nominal_event_rate_hz":str(rate),"nominal_event_rate_hz_decimal":float(rate)}
    if "chorus_tick(ADC2_raw_data - 2048) + 2048"not in irq or "chorus_control_tick(&params)"not in irq:
        raise ValueError("Original update handlers differ")
    if "ADC_EXTERNALTRIG_T2_TRGO"not in s["adc.c"].decode()or "ADC_EXTERNALTRIG_T3_TRGO"not in s["adc.c"].decode():
        raise ValueError("Original ADC triggering differs")
    sr=number(r"#define\s+SAMPLE_RATE\s+(\d+)",s["main.h"].decode())
    smooth=number(r"#define\s+DYN_SMOOTH_SAMPLE_RATE\s+(\d+)\.0f",s["dynamic_smooth.h"].decode())
    lfo=re.search(r"phase_increment\s*=\s*\(\((\d+\.\d+)f\)\s*\*\s*\(_frequency\)\)",s["chorus.c"].decode())
    if lfo is None:raise ValueError("Original LFO scale differs")
    rate=Fraction(result["2"]["nominal_event_rate_hz"])
    length=number(r"#define\s+CHORUS_BUFFER_LENGTH\s+(\d+)",s["chorus.h"].decode())
    return {"nominal_HSI_hz":hsi,"PLL_M_N_R":[pllm,plln,pllr],"nominal_APB1_timer_clock_hz":str(clock),
            "timers":result,"filter_source_sample_rate_hz":sr,"smoothing_source_sample_rate_hz":smooth,
            "lfo_source_phase_increment_coefficient":lfo.group(1),
            "conditional_LFO_frequency_ratio_vs_parameter":float(rate*Fraction(lfo.group(1))/(2**32)),
            "filter_sample_rate_declared_vs_nominal_event_rate_ratio":float(Fraction(sr)/rate),
            "smoothing_sample_rate_declared_vs_nominal_event_rate_ratio":float(Fraction(smooth)/rate),
            "nominal_delay_buffer_length_samples":length,"conditional_buffer_duration_s":float(Fraction(length)/rate),
            "source_sample_rate_matches_nominal_timer":sr==rate,"physical_clock_and_irq_latency_measured":False}

def measure(directory):
    s=pinned(directory);r=timing(s)
    changed=dict(s);changed["tim.c"]=s["tim.c"].replace(b"htim2.Init.Period = 960;",b"htim2.Init.Period = 900;",1)
    try:timing(changed)
    except ValueError:negative=True
    else:raise ValueError("Timer auto-reload mutation escaped")
    names=("main.c","main.h","tim.c","chorus_G431.ioc","stm32g4xx_hal_conf.h","stm32g4xx_it.c","adc.c","dynamic_smooth.h","chorus.c","chorus.h")
    return {"scope":"CHORUS_original_source_nominal_clock_and_declared_sample_rate_divergence",
            "source_sha256":{n:ASSETS[n]["sha256"]for n in names},**r,"mutated_timer_refused":negative,
            "firmware_executed_or_flashed":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
