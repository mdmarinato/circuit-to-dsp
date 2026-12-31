"""Exact literal DigiLFO firmware-to-DAC and analog output pin witnesses."""
import argparse,csv,io,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_digilfo_intake import pinned,inventory
from scripts.check_len_digilfo_wire_graph import measure as graph

def measure(directory):
    files=pinned(directory);inv=inventory(files);parts=graph(directory)["graph"]["pin_partitions"]
    val={r["reference"]:r["value"]for r in inv["rows"]if not r["reference"].endswith("?")}
    ids={};names={}
    for i,p in enumerate(parts):
        for r in p["pins"]:
            ref=r["reference"];k=(ref+"@"+r["stamp"]if ref.endswith("?")else ref)+"."+r["pin"]
            if k in ids:raise ValueError("Duplicate original pin identity")
            ids[k]=i;names[k]=r["pin_name"]
    def check_values(values):
        for r,v in values.items():
            if val[r]!=v:raise ValueError("Original part value differs: "+r)
    check_values({"U1":"L78L05_TO92","U2":"ATmega328P-PU","U3":"MCP4822","U4":"MCP4821","U5":"TL074",
                  "R5":"10K","R7":"20K","R1":"100K","R2":"100K","R19":"100K"})
    groups=[
        ("U2.14","U3.5","U4.5"),("U2.15","U3.2"),("U2.16","U4.2"),("U2.17","U3.4","U4.4"),("U2.19","U3.3","U4.3"),
        ("U4.6","R19.2"),("U3.1","U4.1","R19.1","U2.7","U2.20","U1.1"),("U3.7","U4.7","U2.8","U2.22","U1.2"),
        ("U2.23","R1.1","R2.1","D3.2","D4.1"),("U2.24","J11.2"),("U2.6","J11.6"),("U2.11","J11.8"),("U2.12","J11.16"),
        ("R5.2","R7.1","U5.3"),("U5.1","U5.2","R4.2","R6.2","R8.2")
    ]
    groups.extend([("U5.4","U1.3"),("U5.11","C5.2")])
    lanes=[]
    for i,(port,plus,minus,out,vref,jhdr,jack)in enumerate((("U3.8","U5.12","U5.13","U5.14","R4","10","J6"),
        ("U3.6","U5.5","U5.6","U5.7","R6","15","J7"),("U4.8","U5.10","U5.9","U5.8","R8","20","J8")),1):
        rin=f"R{8+i}";cap=f"C{10+i}";rf=f"R{12+i}";series=f"R{15+i}"
        check_values({rin:"47K",cap:"3N3",rf:"30K",vref:"20K",series:"1K"})
        groups.extend([(port,rin+".2"),(rin+".1",plus,cap+".1"),(minus,rf+".2",vref+".1"),
                  (out,rf+".1",series+".2"),(series+".1","J11."+jhdr),(jack+".T","J10."+jhdr)])
        lanes.append({"firmware_lane":i,"dac_source_pin":port,"dac_pin_name":names[port],"input_resistor":rin,
            "input_shunt_capacitor":cap,"amp_plus":plus,"amp_minus":minus,"amp_output":out,"feedback_resistor":rf,
            "reference_resistor":vref,"output_series_resistor":series,"conditional_header_pin":jhdr,"conditional_panel_jack":jack})
    if any(len({ids[k]for k in g})!=1 for g in groups):raise ValueError("Original declared analog/digital partition differs")
    if any(ids[f"C{i}.2"]!=ids["U1.2"]for i in(11,12,13))or ids["R5.1"]!=ids["U1.1"]or ids["R7.2"]!=ids["U1.2"]:
        raise ValueError("Original filter or VREF ground/supply differs")
    for r in ("J10","J11"):
        if len([k for k in ids if k.startswith(r+".")])!=24:raise ValueError("Original front/back header pin count differs")
    if any(names["J10."+str(i)]!=names["J11."+str(i)]for i in range(1,25)):raise ValueError("Original front/back header names differ")
    bom={r["Ref"]:r for r in csv.DictReader(io.StringIO(files["LFO-DigiVC-BOM.csv"].decode()))}
    expected={"U1":"L78L05ACZ-AP","U2":"ATMEGA328P-PU","U3":"MCP4822-E/P","U4":"MCP4821-E/P","U5":"TL074BCN"}
    if any(bom[k]["ManuPartNum"]!=v for k,v in expected.items()):raise ValueError("Original BOM manufacturer identity differs")
    ino=files["firmware/DigiLFO/DigiLFO.ino"]
    for marker in (b"const byte pinCS1 = 9",b"const byte pinCS2 = 10",b"const byte pinLDAC = 8",b"SPISendToDAC(wLFO1, pinBitCS1, bDACUnitA)",b"SPISendToDAC(wLFO2, pinBitCS1, bDACUnitB)",b"SPISendToDAC(wLFO3, pinBitCS2, bDACUnitA)"):
        if marker not in ino:raise ValueError("Original firmware lane mapping differs")
    return {"scope":"literal_DigiLFO_stamp_preserved_firmware_DAC_analog_output_mapping","source_partition_count":len(parts),
            "source_pin_declarations":sum(len(p["pins"])for p in parts),"critical_partition_witnesses":[list(g)for g in groups],
            "manufacturer_part_numbers":expected,"output_lanes":lanes,
            "firmware_select_and_latch_source_pins":{"CS1":"U2.15","CS2":"U2.16","LDAC":"U2.14"},
            "nominal_condition_reference_divider_ohm":{"top":10000,"bottom":20000},
            "conditional_same_number_named_panel_header":True,"actual_external_panel_mating_verified":False,
            "original_source_renumbered":False,"actual_ADC_DAC_voltage_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory),sort_keys=True,separators=(",",":"),allow_nan=False))
