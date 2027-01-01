"""Exact PIC candidate pin types, mode-selection and threshold conditions."""
import argparse
import json
import subprocess
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SHA="8a826c9381d5bcfe077e61c68071f159815f849e8fb6d46272c33412a0aa6590"
PINS={1:"VDD",2:"GP5",3:"GP4/AN3",4:"GP3/MCLR/VPP",5:"GP2/AN2",6:"GP1/AN1",7:"GP0/AN0",8:"VSS"}
def measure(pdf):
    if pdf.is_symlink()or not pdf.is_file()or sha256(pdf.read_bytes()).hexdigest()!=SHA:raise ValueError("Candidate source differs")
    t=" ".join(subprocess.check_output(["pdftotext","-layout",str(pdf),"-"],text=True).split())
    for phrase in ("VDD 1 8 VSS","GP5/T1CKI/OSC1/CLKIN 2 7 GP0/AN0/CIN+/ICSPDAT/ULPWU",
                   "GP4/AN3/T1G/OSC2/CLKOUT 3 6 GP1/AN1/CIN-/VREF/ICSPCLK","GP3/MCLR/VPP 4 5 GP2/AN2/T0CKI/INT/COUT/CCP1",
                   "GP3/MCLR/VPP GP3 TTL","MCLR ST","0 = GP3/MCLR pin function is digital input, MCLR internally tied to VDD",
                   "D040 with TTL buffer 2.0","D042 MCLR 0.8 VDD","The maximum recommended impedance for analog sources is 10 kΩ."):
        if phrase not in t:raise ValueError("Candidate condition absent: "+phrase)
    src=json.loads((ROOT/"database/source-revision-audits/bmc116-visible-roles-1081.json").read_text())
    upper=11*100000/320000
    return {"scope":"BMC116_PIC12F683_candidate_pin_roles_threshold_and_configuration_boundary",
        "candidate_pdf_sha256":SHA,"revision":"DS41211D","source_roles":src["PIC_visible_pin_roles"],"candidate_pins":PINS,
        "gate_GPIO_type":"TTL","gate_GPIO_high_min_v_at_VDD_5":2.,"gate_MCLR_high_min_v_at_VDD_5":4.,
        "gate_GPIO_low_max_v_at_VDD_5":.8,"MCLRE_0_required_for_GPIO_mode":True,
        "source_no_diode_drop_forced_11v_gate_v":upper,"no_drop_upper_below_MCLR_high":upper<4.,
        "candidate_ADC_recommended_max_source_ohm":10000,"candidate_IO_leakage_abs_max_a":1e-6,
        "actual_config_word_oscillator_ADC_RNG_and_weak_pullups_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--pdf",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().pdf),sort_keys=True,separators=(",",":"),allow_nan=False))
