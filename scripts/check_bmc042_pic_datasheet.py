"""Manufacturer PIC12F683 function candidates and unverified firmware settings."""
import argparse
import json
import math
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc042_intake import pinned
PDF_SHA="8c33bd836b4623099d32059c436984918218d3788e8b3034df322cab1cffc1fb"
URL="https://ww1.microchip.com/downloads/en/DeviceDoc/41211D_.pdf"
PIN_MAP={"1":["VDD","5V"],"2":["GP5","Loop"],"3":["GP4","Time"],"4":["GP3/MCLR/VPP","conditioned input"],
         "5":["GP2/CCP1","PWM"],"6":["GP1/AN1","Decay"],"7":["GP0/AN0","Attack"],"8":["VSS","GND"]}
FRACTIONS=(0.,.05,.1,.125,.25,.5,.75,.875,.9,.95,1.)
def impedance(f):return 100000*f*(1-f)
def measure(directory,manufacturer):
    d=pinned(directory);path=Path(manufacturer)
    if path.is_symlink()or sha256(path.read_bytes()).hexdigest()!=PDF_SHA:raise ValueError("Exact manufacturer DS41211D differs")
    flat=" ".join(subprocess.check_output(["pdftotext","-layout",str(path),"-"],text=True).split())
    for needle in ("DS41211D-page 2","GP5/T1CKI/OSC1/CLKIN","GP4/AN3/T1G/OSC2/CLKOUT","GP3/MCLR/VPP",
                   "GP2/AN2/T0CKI/INT/COUT/CCP1","GP1/AN1/CIN-/VREF/ICSPCLK","GP0/AN0/CIN+/ICSPDAT/ULPWU",
                   "0 = GP3/MCLR pin function is digital input","100 = INTOSCIO oscillator",
                   "maximum recommended impedance for analog sources is 10 kΩ",
                   "PWM period is specified by the PR2 register",
                   "Voltage on MCLR with respect to Vss","Voltage on all other pins with respect to VSS"):
        if needle not in flat:raise ValueError("Manufacturer source token missing: "+needle)
    lo=(1-math.sqrt(.6))/2;hi=1-lo
    rows=[{"electrical_fraction":f,"unloaded_pot_Thevenin_ohm":impedance(f),"above_manufacturer_recommended_source_ohm":impedance(f)>10000}for f in FRACTIONS]
    return {"scope":"BMC042_PIC12F683_manufacturer_candidate_pin_roles_and_ADC_source_impedance",
            "source_sha256":sha256(d["documentation.pdf"]).hexdigest(),"manufacturer_url":URL,"manufacturer_pdf_sha256":PDF_SHA,
            "manufacturer_edition":"DS41211D, 2007","manufacturer_pin_candidates_and_visible_roles":PIN_MAP,
            "GP3_digital_input_requires_MCLRE_zero":True,"GP4_GP5_digital_IO_candidate_INTOSCIO_config_bits":"100",
            "actual_configuration_registers_or_fosc_verified":False,"PWM_period_depends_on":["PR2","oscillator_period","Timer2_prescaler"],
            "actual_PWM_frequency_or_resolution_verified":False,"manufacturer_ADC_recommended_max_source_ohm":10000,
            "ideal_100k_pot_unloaded_Thevenin_max_ohm":25000,"electrical_fraction_interval_above_10k":[lo,hi],
            "rows":rows,"fractions_above_recommended":sum(q["above_manufacturer_recommended_source_ohm"]for q in rows),
            "external_capacitance_does_not_establish_actual_acquisition_or_firmware_timing":True,
            "MCLR_absolute_rating_is_not_operating_input_qualification":True,"native_board_continuity_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);p.add_argument("--manufacturer",type=Path,required=True)
    a=p.parse_args();print(json.dumps(measure(a.directory,a.manufacturer),sort_keys=True,separators=(",",":"),allow_nan=False))
