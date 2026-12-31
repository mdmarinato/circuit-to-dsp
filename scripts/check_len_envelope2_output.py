"""Isolate original Envelope2 output RC, feedback and load network.

Two source value interpretations (literal schematic/BOM value vs manufacturer
code nominal) are explicitly separate and neither identifies installed parts.
Ideal DAC voltage drive and a synthetic finite-gain VCVS are diagnostic only,
not MCP4822/TL072 simulations or complete hardware claims.
"""
import argparse,itertools,json
from hashlib import sha256
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_envelope2_topology import measure as topology
from scripts.spice_decks import ac_responses

FREQS=(1,100,500,1000,2000,5000,10000,20000)
LOADS=(10000,100000,1000000)
GAIN=1000000.
LIMIT=1e-10
VARIANTS={"literal_value":(24000,3.3e-9),"manufacturer_code_nominal":(30000,1e-9)}
SOURCES={
 "resistor":"https://yageogroup.com/content/datasheet/asset/file/YAGEO-MFR_DATASHEET#page=2",
 "capacitor":"https://content.kemet.com/datasheets/F3294_MMK.pdf#page=6",
 "dac":"https://ww1.microchip.com/downloads/en/DeviceDoc/20002249B.pdf#page=17",
}

def deck(r,c,load):
    return "\n".join([".netlist","Vdrive dac 0 AC 1",f"Rin dac plus {r}",f"Cfilter plus 0 {c:.17g}",
                      "Rground minus 0 47k","Rfeedback amp minus 47k",f"Ebench amp 0 plus minus {GAIN:.17g}",
                      "Rseries amp output 51",f"Rload output 0 {load}",".end",""])

def reference(r,c,load,f):
    vin=1/(1+2j*np.pi*f*r*c)
    amp=vin*GAIN/(1+GAIN/2)
    return (vin,amp/2,amp,amp*load/(load+51))

def measure(directory):
    t=topology(directory);idx={v["ref"]:v for v in t["ledger"]}
    # Verify both actual physical paths literally before using the symmetric bench.
    for channel in (0,1):
        letter="AB"[channel];plus=f"Net-(U3{letter}-+)";minus=f"Net-(U3{letter}--)";amp=f"Net-(R{12+channel}-Pad1)"
        checks=((f"R{8+channel}","24K",{plus,f"Net-(U2-V{letter})"},"MFR-12FTF52-30K"),
                (f"C{11+channel}","3N3",{plus,"GND"},"MMK5102J100J01L16.5TA18"),
                (f"R{10+channel}","47K",{minus,"GND"},"MFR-12FTF52-47K"),
                (f"R{12+channel}","47K",{minus,amp},"MFR-12FTF52-47K"),
                (f"R{14+channel}","51R",{amp,f"OUT-{2-channel}"},"MFR-25FBF52-51R"))
        for ref,value,nets,mpn in checks:
            v=idx[ref]
            if (v["value"],set(v["contacts"].values()),v["manufacturer_part"])!=(value,nets,mpn):
                raise ValueError("Original output network differs: "+ref)
    cases=list(itertools.product(VARIANTS,LOADS));decks={f"{name}:{load}":deck(*VARIANTS[name],load) for name,load in cases}
    decks["wrong_series"]=deck(*VARIANTS["literal_value"],10000).replace("Rseries amp output 51","Rseries amp output 510")
    actual=ac_responses(decks,FREQS,probes=("plus","minus","amp","output"));rows=[]
    for name,load in cases:
        target=np.asarray([reference(*VARIANTS[name],load,f) for f in FREQS])
        data=np.asarray(actual[f"{name}:{load}"]);err=float(np.max(abs(data-target)))
        rows.append({"interpretation":name,"load_ohm":load,"max_complex_error":err,
                     "pass":err<=LIMIT,"output_magnitudes":[float(abs(v[3])) for v in data]})
    neg=float(np.max(abs(np.asarray(actual["wrong_series"])-np.asarray([reference(*VARIANTS["literal_value"],10000,f) for f in FREQS]))))
    difference=float(np.max(abs(np.asarray(actual["literal_value:100000"])-np.asarray(actual["manufacturer_code_nominal:100000"]))))
    return {"scope":"actual_isolated_original_output_passive_network_synthetic_VCVS_bench",
            "manufacturer_primary_references":SOURCES,"value_interpretations":VARIANTS,
            "source_conflicts":[{"references":["R8","R9"],"source_value_ohm":24000,"manufacturer_code_nominal_ohm":30000},
                                {"references":["C11","C12"],"source_value_f":3.3e-9,"manufacturer_code_nominal_f":1e-9},
                                {"references":["R16","R17"],"source_value_ohm":100000,"manufacturer_code_nominal_ohm":10000}],
            "capacitor_code_basis":"MMK5 102K100J01 family table 0.0010 uF; 332K100J01 family table 0.0033 uF; exact J packaged item not verified",
            "dac_nominal_code_step_volts":.001,"dac_nominal_full_scale_volts":4.095,"dac_actual_transfer_measured":False,
            "synthetic_vcvs_gain":GAIN,"frequencies_hz":FREQS,"rows":rows,"observations":len(rows)*len(FREQS)*4,
            "limit":LIMIT,"negative_control":{"wrong_series_max_complex_error":neg,"refused":neg>LIMIT},
            "interpretation_max_complex_difference_at_100k_load":difference,
            "both_literal_channel_topologies_verified":True,"installed_parts_verified":False,
            "TL072_model_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory),sort_keys=True,separators=(",",":"),allow_nan=False))
