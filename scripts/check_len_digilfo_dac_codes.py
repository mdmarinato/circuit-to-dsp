"""Primary DAC documented nominal voltage mapping of actual emulated SPI words."""
import argparse,json,re,subprocess,sys
from hashlib import sha256
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_digilfo_analog_topology import measure as topology
from scripts.check_len_digilfo_avr_frames import run,parse,ELF_SHA
from scripts.check_len_digilfo_avr_words import FRAME_SHA
PDFS={
 "MCP4821":("https://ww1.microchip.com/downloads/en/devicedoc/22244b.pdf","e4bf1d222bf746efca9cbc5e7f10518b19bb1cefebcadf35a337d5e3460df9da"),
 "MCP4822":("https://ww1.microchip.com/downloads/en/devicedoc/20002249b.pdf","1f0b231636222ea5bf4147dde3e54a7c1a2f39b0eac14e2e4320ff8d2a4dc765")}
def verify_pdf(path,part):
    url,h=PDFS[part]
    if sha256(path.read_bytes()).hexdigest()!=h:raise ValueError("Exact primary DAC PDF differs")
    s=subprocess.check_output(["pdftotext","-layout",str(path),"-"],text=True,timeout=30)
    if not re.search(part+r"\s+1x\s+2\.048V/4096 = 0\.5 mV",s)or not re.search(r"\(n = 12\)\s+2x\s+4\.096V/4096 = 1 mV",s)or "2 for <GA> bit = 0"not in s or "1 for <GA> bit = 1"not in s:
        raise ValueError("Exact manufacturer nominal DAC equation evidence differs")
    return {"URL":url,"sha256":h,"nominal_internal_reference_V":2.048,"bits":12,"gain2_nominal_millivolts_per_code":1}

def decode(word,lane):
    if lane not in(1,2,3)or not 0<=word<=65535:raise ValueError("Invalid DAC lane/word")
    # Original commands active, gain2, reserved bit clear, A/B/A selection.
    if word&0xf000!=(0x9000 if lane==2 else 0x1000):raise ValueError("Unexpected original active/gain/channel DAC command")
    code=word&0xfff
    return code,code # Microchip Equation 4-1, 2*2.048/4096 V per D, exactly 1 mV.

def measure(directory,elf,simavr,single,dual):
    top=topology(directory);docs={"MCP4821":verify_pdf(single,"MCP4821"),"MCP4822":verify_pdf(dual,"MCP4822")}
    prior=(ROOT/"database/source-revision-audits/len-digilfo-avr-frames-569.json").read_bytes()
    if sha256(prior).hexdigest()!=FRAME_SHA:raise ValueError("Original frame receipt changed")
    prior=json.loads(prior);traces=run(elf,simavr);results=[]
    for i,raw in enumerate(traces):
        if sha256(raw).hexdigest()!=prior["observations"][i]["raw_trace_sha256"]:raise ValueError("Exact original AVR observations changed")
        frames,_,_=parse(raw);lane_values=[[]for _ in range(3)]
        for r in frames:
            for j,w in enumerate(r["words"],1):
                c,mv=decode(w,j)
                # independent integer evaluation of the manufacturer nominal
                # expression (4096 mV gain2 / 4096 DAC codes).
                if Fraction(mv,1)!=Fraction(2048*2*c,4096):raise ValueError("Nominal code equation differs")
                lane_values[j-1].append(mv)
        results.append({"scenario":i,"frames":len(frames),"lane_min_max_nominal_mV":[[min(v),max(v)]for v in lane_values],
                        "lane_unique_codes":[len(set(v))for v in lane_values],
                        "lane_code_stream_sha256":[sha256(b"".join(x.to_bytes(2,"little")for x in v)).hexdigest()for v in lane_values]})
    controls=[]
    for name,w,lane in (("wrong_gain",0x3000,1),("shutdown",0x0000,1),("wrong_B",0x9000,1),("wrong_A",0x1000,2)):
        try:decode(w,lane)
        except ValueError:controls.append({"control":name,"refused":True})
        else:raise ValueError("Wrong original command accepted")
    return {"scope":"actual_emulated_SPI_codes_to_documented_nominal_DAC_voltage_only","exact_ELF_sha256":ELF_SHA,
            "primary_DAC_datasheets":docs,"source_lane_pin_identities":[x["dac_source_pin"]for x in top["output_lanes"]],
            "observations":results,"nominal_voltage_comparisons":3*sum(x["frames"]for x in results),
            "nominal_voltage_bounds_mV":[0,4095],"negative_command_controls":controls,
            "actual_DAC_offset_INL_and_settling_qualified":False,"actual_supply_and_analog_output_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("directory","elf","simavr","single","dual"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args();print(json.dumps(measure(a.directory,a.elf,a.simavr,a.single,a.dual),sort_keys=True,separators=(",",":"),allow_nan=False))
