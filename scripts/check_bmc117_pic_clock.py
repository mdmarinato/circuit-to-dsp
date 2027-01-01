"""Candidate PIC12F683 clock and ADC timing constraints, not recovered firmware."""
import argparse
import json
import subprocess
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SHA="8a826c9381d5bcfe077e61c68071f159815f849e8fb6d46272c33412a0aa6590"
FOSC=20e6
DIVIDERS={2:"000",4:"100",8:"001",16:"101",32:"010",64:"110"}
def measure(pdf):
    if not pdf.is_file() or pdf.is_symlink() or sha256(pdf.read_bytes()).hexdigest()!=SHA:raise ValueError("Candidate data sheet differs")
    s=" ".join(subprocess.check_output(["pdftotext","-layout",str(pdf),"-"],text=True).split())
    for phrase in ("010 = HS oscillator: High-speed crystal/resonator on GP4/OSC2/CLKOUT and GP5/OSC1/CLKIN",
                   "D001D 4.5 — 5.5 V FOSC < = 20 MHz","FOSC/32 010 1.6 μs","FOSC/64 110 3.2 μs",
                   "AD130* TAD A/D Clock Period 1.6 — 9.0 μs TOSC-based, VREF ≥ 3.0V",
                   "3.0 — 9.0 μs TOSC-based, VREF full range","AD131 TCNV Conversion Time — 11 — TAD",
                   "FRC clock source is only recommended if the conversion will be performed during Sleep"):
        if phrase not in s:raise ValueError("Candidate source condition missing: "+phrase)
    src=json.loads((ROOT/"database/source-revision-audits/bmc117-intake-1099.json").read_text())
    if src["external_crystal_hz"]!=FOSC:raise ValueError("Source crystal differs")
    rows=[]
    for n,bits in DIVIDERS.items():
        tad=n/(FOSC/1e6)
        rows.append({"divider":n,"ADCS_bits":bits,"TAD_us":tad,"conversion_11TAD_us":11*tad,
                     "admissible_if_VREF_ge_3V":1.6<=tad<=9.0,"admissible_full_VREF_range":3.0<=tad<=9.0})
    rates=[{"author_frequency_hz":f,"conditional_half_period_instruction_cycles":FOSC/4/(2*f)}for f in src["author_pitch_range_hz"]]
    return {"scope":"BMC117_original_crystal_against_candidate_PIC12F683_DS41211D_clock_requirements","candidate_pdf_sha256":SHA,
            "candidate_supply_at_20MHz_v":[4.5,5.5],"source_crystal_hz":FOSC,"instruction_cycle_us":4/(FOSC/1e6),
            "candidate_HS_FOSC_bits":"010","clock_rows":rows,"half_period_arithmetic":rates,
            "FRC_awake_recommended_above_1MHz":False,"actual_OSC_mode_ADCS_bits_timers_ADC_acquisition_program_qualified":False,
            "whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--pdf",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().pdf),sort_keys=True,separators=(",",":"),allow_nan=False))
