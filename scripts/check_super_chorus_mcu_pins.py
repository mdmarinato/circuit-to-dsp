"""Original IOC/HAL pins mapped to exact ST UFQFPN32 candidate, not native PCB."""
import argparse
import json
import re
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_super_chorus_intake import pinned,ASSETS
DOC="STM32G431KB.pdf"
DOC_SHA="c2e903e3de4b05c0b5d77e5bfda037ce65e8652c41f7a4fe092f6893c870f6e9"
URL="https://www.st.com/resource/en/datasheet/stm32g431kb.pdf"
PINS={"PA0":(5,"ADC2_IN1","ADC12_IN1"),"PA2":(7,"ADC1_IN3","ADC1_IN3"),
      "PA4":(9,"COMP_DAC11_group","DAC1_OUT1"),"PA5":(10,"COMP_DAC12_group","DAC1_OUT2"),
      "PA6":(11,"GPIO_Output","ADC2_IN3"),"PA7":(12,"GPIO_Output","ADC2_IN4"),
      "PB0":(13,"GPIO_Output","ADC1_IN15"),"PA8":(18,"S_TIM1_CH1","TIM1_CH1")}

def extract(filename,a,b):
    return subprocess.check_output(["pdftotext","-f",str(a),"-l",str(b),"-layout",str(filename),"-"],text=True)

def measure(directory):
    f=pinned(directory);p=Path(directory)/DOC
    if p.is_symlink()or not p.is_file()or sha256(p.read_bytes()).hexdigest()!=DOC_SHA:raise ValueError("Exact ST drawing differs")
    fig=extract(p,44,44);table=extract(p,51,56)
    if "Figure 5. STM32G431x6/x8/xB UFQFPN32 pinout"not in fig or "Exposed pad"not in fig:raise ValueError("Original package drawing absent")
    ioc=dict(line.split("=",1)for line in f["chorus_G431.ioc"].decode().splitlines()if "="in line)
    if ioc["Mcu.UserName"]!="STM32G431KBUx"or b"STM32G431KBU3,U4,QFN50P500X500X60-33N"not in f["chorus_REV1_JLCBOM.csv"]:
        raise ValueError("Original target package differs")
    for token in ("PA2     ------> ADC1_IN3","PA0     ------> ADC2_IN1"):
        if token not in f["adc.c"].decode():raise ValueError("Original ADC HAL relation differs")
    for token in ("PA4     ------> DAC1_OUT1","PA5     ------> DAC1_OUT2"):
        if token not in f["dac.c"].decode():raise ValueError("Original DAC HAL relation differs")
    if "PA8     ------> TIM1_CH1"not in f["tim.c"].decode():raise ValueError("Original timer HAL relation differs")
    lines=table.splitlines();rows=[]
    for pin,(number,signal,capability) in PINS.items():
        matches=[i for i,line in enumerate(lines)if re.match(rf"\s*{number}\s+{number}\s+",line)and re.search(rf"\b{pin}\s+I/O",line)]
        if len(matches)!=1:raise ValueError("Missing manufacturer numbered row: "+pin)
        i=matches[0];near=" ".join(lines[max(0,i-4):i+5])
        if capability not in near or ioc.get(pin+".Signal")!=signal:raise ValueError("Source/part pin role differs: "+pin)
        rows.append({"pin_name":pin,"manufacturer_UFQFPN32_pin":number,"IOC_signal":signal,
                     "manufacturer_capability_crosscheck":capability,"source_label":ioc.get(pin+".GPIO_Label")})
    irq=f["stm32g4xx_it.c"].decode();dac=f["dac.c"].decode()
    if "HAL_DAC_SetValue(&hdac1, DAC_CHANNEL_1, DAC_ALIGN_12B_R,"not in irq or "HAL_DAC_SetValue(&hdac1, DAC_CHANNEL_2, DAC_ALIGN_12B_R, 2047)"not in dac:
        raise ValueError("Original channel assignment differs")
    return {"scope":"CHORUS_original_IOC_HAL_and_ST_UFQFPN32_candidate_pin_number_mapping",
            "official_datasheet_url":URL,"official_datasheet_sha256":DOC_SHA,"pin_figure_page":44,"table_pages":[51,56],
            "source_sha256":{k:ASSETS[k]["sha256"]for k in ("chorus_G431.ioc","chorus_REV1_JLCBOM.csv","adc.c","dac.c","tim.c","stm32g4xx_it.c")},
            "rows":rows,"DAC1_OUT1_audio_updated_in_reviewed_TIM2_ISR":True,"DAC1_OUT2_initial_2047_in_source":True,
            "DAC1_OUT2_physical_function_unknown":True,"native_DipTrace_pad_to_net_mapping_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
