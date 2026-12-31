"""Partial numbered schematic and static firmware role concordance; never execute firmware."""
import argparse,json,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_super_phrsr_intake import pinned,HASHES
from scripts.check_super_vcas_visual_boundary import bom_rows

BOM="jlcpcb/PHRSR_2021_V7_JLCBOM.csv"
PDF="PHRSR_REV7_SCHEMATIC.pdf"
MAIN="firmware/PHRSR_V4/Core/Src/main.c"
HEADER="firmware/PHRSR_V4/Core/Inc/pin_map.h"
# Manually reviewed printed MCU pin labels, not inferred physical pad mapping.
PINS={"PA1":[7,"S1"],"PA2":[8,"S2"],"PB4":[27,"S3"],"PB7":[30,"CLK_IN"],
      "PB6":[29,"CLK_NRML_via_1k"],"PB0":[14,"DC_ADC1_11"],"PB1":[15,"RATE_ADC1_12"],
      "PA4":[10,"DAC1_CH1"],"PA5":[11,"DAC1_CH2"],"PA6":[12,"DAC2_CH1"]}

def uncomment(s):
    return re.sub(r"/\*.*?\*/|//[^\n]*","",s,flags=re.S)

def roles(main,header,bom):
    code=uncomment(main.decode("utf-8"));h=uncomment(header.decode("utf-8"))
    defs=dict(re.findall(r"#define\s+(\w+)\s+GPIO_Pin_(\d+)",h))
    reads=dict((state,"P"+port+defs[macro])for state,port,macro in
               re.findall(r"(\w+_state)\s*=\s*GPIO_ReadInputDataBit\(GPIO([AB]),\s*(\w+)\);",code))
    expected={"left_button_state":"PB4","right_button_state":"PA1","steps_button_state":"PA2","clk_in_state":"PB7"}
    if reads!=expected:raise ValueError("Original GPIO roles differ")
    if defs!={"LEFT_BUTTON":"4","CLOCK_IN":"7","RATE_POT":"1","DC_POT":"0","RIGHT_BUTTON":"1","STEPS_BUTTON":"2"}:
        raise ValueError("Original GPIO macro roles differ")
    if not all(re.search(p,code)for p in (r"rate_pot_val\s*\+=\s*\(ADC\[1\]",r"DC_pot_val\s*\+=\s*\(ADC\[0\]",
           r"DAC_SetChannel1Data\(DAC1,\s*DAC_Align_12b_R,\s*seq_b\[seq_b_index\]\)",
           r"DAC_SetChannel2Data\(DAC1,\s*DAC_Align_12b_R,\s*seq_a\[seq_a_index\]\)",
           r"DAC_SetChannel1Data\(DAC2,\s*DAC_Align_12b_R,\s*4095\)",
           r"DAC_SetChannel1Data\(DAC2,\s*DAC_Align_12b_R,\s*0\)",
           r"if\s*\(clk_in_state == 0\)\s*\{\s*if\s*\(last_clk_in_state == 1\)")):
        raise ValueError("Original ADC/DAC/clock expressions differ")
    r=bom_rows(bom)
    if any(r.get(k)!=v for k,v in {"U2":"STM32F334K8","C8":"*RST* DNP","D4":"VAOL-3LAE2","D5":"VAOL-3LAE2","D6":"VAOL-3LAE2",
                                   "R9":"P0915N-EC15BR10K","R13":"P0915N-EC15BR10K"}.items()):
        raise ValueError("Original BOM role differs")
    return reads

def measure(directory):
    f=pinned(directory);reads=roles(f[MAIN],f[HEADER],f[BOM]);negative=[]
    for name,main,header,bom in (
        ("swapped_button",f[MAIN],f[HEADER].replace(b"LEFT_BUTTON \t\tGPIO_Pin_4",b"LEFT_BUTTON \t\tGPIO_Pin_5"),f[BOM]),
        ("swapped_sequence",f[MAIN].replace(b"seq_b[seq_b_index]);",b"seq_a[seq_a_index]);",1),f[HEADER],f[BOM]),
        ("silent_LED_correction",f[MAIN],f[HEADER],f[BOM].replace(b"VAOL-3LAE2",b"VAOL-3MAE2"))):
        try:roles(main,header,bom)
        except ValueError:negative.append(name)
        else:raise ValueError("Role control escaped: "+name)
    return {"scope":"original_PHRSR_partial_manual_printed_pins_and_static_firmware_IO_roles",
            "source_sha256":{k:HASHES[k]for k in (BOM,PDF,MAIN,HEADER)},
            "visible_MCU_signal_pins":PINS,
            "static_firmware_GPIO_reads":reads,
            "firmware_button_to_schematic_switch":{"left":"S3","right":"S1","steps":"S2"},
            "physical_panel_switch_orientation_qualified":False,
            "firmware_ADC_buffer_indices":{"DC":0,"RATE":1},"actual_ADC_sequence_config_qualified":False,
            "firmware_sequence_to_visible_output":{"seq_b":["DAC1_CH1","AOUT"],"seq_a":["DAC1_CH2","BOUT"]},
            "firmware_clock_DAC":["DAC2_CH1","CLK"],"firmware_detected_CLK_IN_transition":"GPIO falling 1 to 0",
            "visible_external_clock_front_end":"100k base feed, MMBT3904 collector CLK_IN, 1N4148WS base clamp",
            "visible_normal_clock_line":"PB6 via 1k to jack normal pin 1","physical_jack_pin_remap_qualified":False,
            "visible_OPAMP_signal_paths":{"AOUT":"U4.2","BOUT":"U3.2","CLK":"U5.2"},
            "visible_AOUT_BOUT_feedback_cap_F":1e-9,"visible_CLK_feedback_cap_F":None,
            "visible_output_feedback_and_ground_resistor_ohm":100000,"visible_output_series_resistor_ohm":1000,
            "visible_LED_PDF_orderable":"VAOL-3MAE2","LED_BOM_orderable":"VAOL-3LAE2",
            "installed_LED_orderable":None,"reset_cap_population":"DNP",
            "negative_controls":negative,"native_pin_net_export_qualified":False,
            "firmware_source_to_binary_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
