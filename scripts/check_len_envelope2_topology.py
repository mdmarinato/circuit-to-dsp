"""Original Envelope2 declared contact ledger and literal firmware pin map."""
import argparse,csv,io,json,re
from pathlib import Path
import sys
from xml.etree import ElementTree as ET
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_envelope2_intake import pinned,export_xml
from scripts.check_len_mixer1_intake import review_xml
from scripts.check_len_mixer2_intake import pinless_inventory

MCU={
 1:"/Main/~{RESET}",2:"/Main/UART_RX",3:"/Main/UART_TX",4:"GATE-1",5:"GATE-2",6:"IN-SW-LOGLIN-1",
 7:"+5V",8:"GND",9:"Net-(U1-(PCINT6/TOSC1/PB6)XTAL1)",10:"Net-(U1-(PCINT7/TOSC2/PB7)XTAL2)",
 11:"Net-(U1-(PCINT21/OC0B/T1/PD5)d5)",12:"Net-(U1-(PCINT22/OC0A/AIN0/PD6)d6)",
 13:"IN-SW-LOGLIN-2",14:"/Main/~{LDAC}",15:"/Main/ADC-SEL",16:"/Main/~{SPI-CS}",17:"/Main/SPI-MOSI",
 18:"unconnected-(U1-(PCINT4/MISO/PB4)d12-Pad18)",19:"/Main/SPI-SCLK",20:"+5V",21:"Net-(U1-AREF)",
 22:"GND",23:"IN-POT-A-1",24:"IN-POT-D-1",25:"IN-POT-A-2",26:"IN-POT-D-2",27:"IN-POT-S-BOTH",28:"IN-POT-R-BOTH",
}
DAC={1:"+5V",2:"/Main/~{SPI-CS}",3:"/Main/SPI-SCLK",4:"/Main/SPI-MOSI",5:"/Main/~{LDAC}",6:"Net-(U2-VB)",7:"GND",8:"Net-(U2-VA)"}
MUX={1:"/Main/ADC-SEL",2:"IN-POT-S-1",3:"IN-POT-S-BOTH",4:"GND",5:"GND",6:"IN-POT-R-1",7:"IN-POT-R-BOTH",
     8:"/Main/ADC-SEL",9:"/Main/ADC-SEL",10:"IN-POT-S-2",11:"IN-POT-S-BOTH",12:"+5V",13:"+5V",
     14:"IN-POT-R-BOTH",15:"IN-POT-R-2",16:"/Main/ADC-SEL"}


def review(xml):
    a=review_xml(xml)
    if (a["components"],a["nets"],a["contacts"],a["declared_unit_contacts"])!=(69,53,228,228) or a["declared_missing_from_xml"] or a["observed_without_unit_declaration"]:
        raise ValueError("Exact original contact population differs.")
    root=ET.fromstring(xml);parts={v.get("ref"):v for v in root.findall("components/comp")};contacts={ref:{} for ref in parts}
    for net in root.findall("nets/net"):
        for n in net.findall("node"):contacts[n.get("ref")][n.get("pin")]=net.get("name")
    def fields(ref):return {v.get("name"):v.text for v in parts[ref].findall("fields/field")}
    def expect(ref,value,pins,mpn=None):
        if parts[ref].findtext("value")!=value or contacts[ref]!={str(k):v for k,v in pins.items()} or (mpn is not None and fields(ref).get("ManufacturerPartNum")!=mpn):raise ValueError("Exact source contact/value differs: "+ref)
    expect("U1","ATmega328P-PU",MCU,"ATMEGA328P-PU")
    expect("U2","MCP4822",DAC,"MCP4822-E/P")
    expect("U4","DG413",MUX,"DG413DJZ")
    expect("U3","TL072",{1:"Net-(R12-Pad1)",2:"Net-(U3A--)",3:"Net-(U3A-+)",4:"-12V",
                         5:"Net-(U3B-+)",6:"Net-(U3B--)",7:"Net-(R13-Pad1)",8:"+12V"},"TL072BCP")
    expect("Y1","16MHz",{1:MCU[10],2:"GND",3:MCU[9]},"CSTLS16M0X53Z-A0")
    for c in (1,2):
        jo=2*(c-1);gate=f"IN-GATE-{c}";out=f"OUT-{c}"
        expect(f"J{1+jo}","WQP-PJ398",{"S":"GND","T":gate,"TN":"IN-GATE-BUS" if c==1 else "IN-GATE-1"})
        expect(f"J{2+jo}","WQP-PJ398",{"S":"GND","T":out,"TN":f"unconnected-(J{2+jo}-PadTN)"})
        expect(f"SW{c}","SPDT",{1:f"IN-SW-LOGLIN-{c}",2:"GND"},"10TC410")
        expect(f"R{15+c}","100K",{1:f"GATE-{c}",2:gate},"MFR-12FRF52-10K")
        expect(f"D{7+2*c}","1N5711",{1:f"GATE-{c}",2:"GND"},"1N5711")
        expect(f"D{8+2*c}","1N5711",{1:"+5V",2:f"GATE-{c}"},"1N5711")
        for i,control in enumerate("ADSR",1):
            expect(f"RV{4*(c-1)+i}","100K",{1:"GND",2:f"IN-POT-{control}-{c}",3:"+5V"},"RD901F-40-15R1-B100K-00DL1")
    expect("JP1","GATE-BUS",{1:"Net-(J9-GATE)",2:"IN-GATE-BUS",3:"GND"})
    expect("J9","Conn_Eurorack_16",{**{i:"-12V" if i<=2 else "GND" if i<=8 else "+12V" if i<=10 else "+5V" for i in range(1,13)},
        13:"unconnected-(J9-CV-Pad13)",14:"unconnected-(J9-Pad14)",15:"Net-(J9-GATE)",16:"Net-(J9-GATE)"})
    if contacts["J5"]!=contacts["J6"] or contacts["J7"]!=contacts["J8"] or len(contacts["J5"])!=11 or len(contacts["J7"])!=8:
        raise ValueError("Exact mating contact set differs.")
    for ref,v,nets,part in (("R8","24K",{"1":"Net-(U3A-+)","2":"Net-(U2-VA)"},"MFR-12FTF52-30K"),
        ("R9","24K",{"1":"Net-(U3B-+)","2":"Net-(U2-VB)"},"MFR-12FTF52-30K"),
        ("C11","3N3",{"1":"Net-(U3A-+)","2":"GND"},"MMK5102J100J01L16.5TA18"),
        ("C12","3N3",{"1":"Net-(U3B-+)","2":"GND"},"MMK5102J100J01L16.5TA18"),
        ("R14","51R",{"1":"OUT-2","2":"Net-(R12-Pad1)"},None),
        ("R15","51R",{"1":"OUT-1","2":"Net-(R13-Pad1)"},None)):
        expect(ref,v,nets,part)
    ledger=[{"ref":ref,"value":p.findtext("value"),"manufacturer_part":fields(ref).get("ManufacturerPartNum"),
             "contacts":contacts[ref]} for ref,p in parts.items()]
    return {"scope":"original_Envelope2_literal_unique_contact_ledger_and_pin_map",
            "coverage":a,"ledger":ledger,"pinless_components":pinless_inventory(xml),"mating_contact_pairs":19,
            "gate_normals":{"J1.TN":"IN-GATE-BUS","J3.TN":"IN-GATE-1"},
            "source_certified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


def firmware_review(files,ledger):
    sketch=files["firmware/Envelope2/Envelope2.ino"].decode("ascii").replace("\r","")
    snippets=("const byte pinGate1 = 2;","const byte pinGate2 = 3;","const byte pinSwLogLin1 = 4;",
              "const byte pinSwLogLin2 = 7;","const byte pinChannelSel = 9;","const byte pinCS1 = 10;",
              "const byte pinLDAC = 8;","ADSREnvelope envelope1(0, 1, 4, 5, pinSwLogLin1, pinGate1);",
              "ADSREnvelope envelope2(2, 3, 4, 5, pinSwLogLin2, pinGate2);","const word freqTimer = 20000;",
              "const word compareTimer = 799;","const byte bitsTimerPrescaler = 0b001;",
              "setBit(TCCR1B, WGM12);","SPISendToDAC(envelope1.CurrentOutput(), pinBitCS1, bDACUnitB);",
              "SPISendToDAC(envelope2.CurrentOutput(), pinBitCS1, bDACUnitA);")
    for snippet in snippets:
        if sketch.count(snippet)!=1:raise ValueError("Exact firmware declaration differs.")
    start=sketch.index("ISR(TIMER1_COMPA_vect)");end=sketch.index("void initGateInterrupts()",start)
    irq=sketch[start:end]
    if not irq.index("SPISendToDAC(envelope1.CurrentOutput()")<irq.index("envelope1.Increment()"):
        raise ValueError("DAC update order differs.")
    # Preserve literal BOM value/part-code pairs without assuming which is actual hardware.
    bom=list(csv.DictReader(io.StringIO(files["Envelope2-BOM.csv"].decode("utf-8-sig"))))
    byref={ref:v for v in bom for ref in v["Ref"].split()}
    indexed={v["ref"]:v for v in ledger}
    suspicious=[]
    for ref in ("R8","R9","R16","R17","C11","C12"):
        b=byref[ref];s=indexed[ref]
        if b["Value"]!=s["value"] or b["ManuPartNum"]!=s["manufacturer_part"]:
            raise ValueError("Literal BOM record differs from schematic.")
        suspicious.append({"reference":ref,"schematic_and_bom_value":s["value"],"manufacturer_code":s["manufacturer_part"],
                           "installed_value_verified":False})
    return {"nominal_resonator_hz":16000000,"timer_compare":799,"timer_prescaler":1,
            "conditional_compare_interrupt_rate_hz":16000000/(799+1),
            "firmware_declared_tick_rate_hz":20000,"actual_AVR_timer_measured":False,
            "dac_outputs_before_increment":True,"dac_channel_to_output":{"B":"OUT-1","A":"OUT-2"},
            "hardware_value_code_review_required":suspicious,"installed_parts_verified":False}


def controls(xml):
    rows=[]
    for label,ref,pin,target in (("wrong_GATE_1","U1","4","GND"),("wrong_mux","U4","1","GND"),
        ("swapped_DAC_channel","R14","1","OUT-1"),("wrong_normal","J3","TN","GND"),
        ("wrong_rate_adc","U1","28","GND"),("wrong_bus_jumper","JP1","1","GND")):
        r=ET.fromstring(xml);nets=r.findall("nets/net");dest,=[n for n in nets if n.get("name")==target]
        old,node=next((n,p) for n in nets for p in n.findall("node") if (p.get("ref"),p.get("pin"))==(ref,pin))
        old.remove(node);dest.append(node)
        try:review(ET.tostring(r))
        except ValueError as e:rows.append({"control":label,"refused":True,"reason":str(e)})
        else:raise ValueError("Changed contact unexpectedly accepted.")
    return rows


def measure(directory):
    files=pinned(directory);xml,_=export_xml(files);r=review(xml)
    r["firmware"]=firmware_review(files,r["ledger"]);r["negative_controls"]=controls(xml);return r


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory),indent=2,allow_nan=False))
