"""Manually read pin labels from exact two-page author PDF; not native netlist."""
import argparse,csv,io,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_super_scanner_intake import pinned,HASHES
# Review node names are local labels, not claimed original DipTrace net names.
ROOT_PINS={
"C1":("GND","+12V"),"C2":("-12V","GND"),"C3":("+12V","GND"),"C4":("GND","+5V"),"C5":("GND","-12V"),
"D1":("+12V","raw_plus"),"D2":("+5V","GND"),"D3":("raw_minus","-12V"),
"J1":("NC_J1_1","cv1","GND"),"J3":("NC_J3_1","cv3","GND"),
"R1":("minusB","cv1_wiper","minusA"),"R2":("cv1","cv1_wiper"),"R3":("+12V","+5V"),
"R4":("cv3","minusA"),"R5":("GND","offset_wiper","+5V"),"R6":("offset_wiper","minusA"),
"R7":("minusA","ampA"),"R8":("ampA","minusB"),"R9":("minusB","scan_in"),
"R10":("offset_top","+5V"),"R11":("offset_highmid","offset_top"),"R12":("offset_lowmid","offset_highmid"),
"R13":("offset_bottom","offset_lowmid"),"R14":("GND","offset_bottom"),
"U1":("ampA","minusA","GND","-12V","GND","minusB","scan_in","+12V")}
ROOT_VALUE={
**{f"C{i}":v for i,v in enumerate(("100nf 50v","100nf 50v","10uF 50v","100nf 50v","10uF 50v"),1)},
"D1":"1N4148WS","D2":"LM4040 5V","D3":"1N4148WS","J1":"WQP-WQP518MA","J2":"EUROPWR-10p","J3":"WQP-WQP518MA",
"R1":"P0915N-EC15BR100K","R2":"86.6kΩ 0603","R3":"6.8kΩ 0603","R4":"86.6kΩ 0603","R5":"P0915N-EC15BR100K","R6":"86.6kΩ 0603",
**{f"R{i}":"100kΩ 0603"for i in range(7,15)},"U1":"TL072CD"}
CHANNEL_PINS={
"C6":("GND","+12V"),"C7":("-12V","GND"),"D4":("led_sense","led_drive"),"D5":("led_drive","led_sense"),
"D6":("jack_tip","diode_output_anode"),"D7":("NEXT","plusA"),
"J4":("jack_normal","jack_tip","GND"),
"R15":("GND","led_sense"),"R16":("IN","minusA"),"R17":("minusA","ampA"),
"R18":("LAST","minusC"),"R19":("minusC","ampC"),"R20":("ampC","diode_output_anode"),
"R21":("ampA","plusC"),"R22":("IN","plusA"),"R23":("GND","plusC"),"R24":("GND","jack_normal"),
"U2":("ampA","minusA","plusA","+12V","OFFSET","NEXT","NEXT","ampC","minusC","plusC","-12V","jack_tip","led_sense","led_drive")}
CHANNEL_VALUE={"C6":"100nf 50v","C7":"100nf 50v","D4":"VAOL-3LAE2","D5":"1N4148WS","D6":"1N4148WS","D7":"1N4148WS","J4":"WQP-WQP518MA",
"R15":"2kΩ 0603","R18":"20kΩ 0603","R20":"220Ω 0603","R21":"20kΩ 0603","U2":"TL074PW",
**{f"R{i}":"100kΩ 0603"for i in (16,17,19,22,23,24)}}
J2_VISIBLE={"1":"raw_minus","3":"GND","5":"GND","7":"GND","9":"raw_plus"}
HIERARCHY=[
{"position":"top","IN":"scan_in","OFFSET":"offset_top","LAST":"next_below_1","NEXT":"NC_top_NEXT"},
{"position":"highmid","IN":"scan_in","OFFSET":"offset_highmid","LAST":"next_below_2","NEXT":"next_below_1"},
{"position":"lowmid","IN":"scan_in","OFFSET":"offset_lowmid","LAST":"next_below_3","NEXT":"next_below_2"},
{"position":"bottom","IN":"scan_in","OFFSET":"offset_bottom","LAST":"GND","NEXT":"next_below_3"}]

def audit_bom(raw):
    rows=list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))
    actual={r.strip():b["Comment"]for b in rows for r in b["Designator"].split(",")}
    expected={**ROOT_VALUE,**{f"{r}_{i}":v for i in range(1,5)for r,v in CHANNEL_VALUE.items()}}
    if actual!=expected:raise ValueError("Visual candidate expressions do not match original BOM identities/values")
    return len(actual)

def measure(directory):
    f=pinned(directory);count=audit_bom(f["jlcpcb/scanner_REV2_JLCBOM.csv"])
    neg=f["jlcpcb/scanner_REV2_JLCBOM.csv"].replace(b"86.6k",b"82.0k",1)
    try:audit_bom(neg)
    except ValueError:control=True
    else:raise ValueError("Wrong resistor value escaped BOM audit")
    return {"scope":"manual_visual_pin_ledger_of_exact_author_PDF_and_BOM_not_native_export","source_PDF_sha256":HASHES["SCANNER_REV2_SCHEMATIC.pdf"],
            "source_BOM_sha256":HASHES["jlcpcb/scanner_REV2_JLCBOM.csv"],"root_numbered_pins":ROOT_PINS,
            "connector_J2_drawn_numbered_pins":J2_VISIBLE,"connector_J2_even_pins_not_inferred":[2,4,6,8,10],
            "one_channel_template_numbered_pins":CHANNEL_PINS,"hierarchy_by_visual_position":HIERARCHY,
            "physical_channel_suffix_to_position_not_verified":True,"root_components":len(ROOT_VALUE),"template_components":len(CHANNEL_VALUE),
            "BOM_expanded_components":count,"visual_numbered_contacts_including_NC":sum(map(len,ROOT_PINS.values()))+len(J2_VISIBLE)+4*sum(map(len,CHANNEL_PINS.values())),
            "wrong_BOM_resistor_refused":control,"jack_R24_connected_to_normal_not_tip":True,
            "native_export_and_physical_jack_state_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
