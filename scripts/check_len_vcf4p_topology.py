"""Exact original SSI2140 four-pole VCF literal contact and stage ledger."""
import argparse,json,sys
from pathlib import Path
from xml.etree import ElementTree as ET
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_vcf4p_intake import pinned,export_xml,review_xml
from scripts.check_len_mixer2_intake import pinless_inventory

SSI={1:"Net-(U1B-OUT)",2:"Net-(U1B-CAP)",3:"Net-(U1B-IN)",4:"Net-(U1A-OUT)",
     5:"Net-(U1A-CAP)",6:"Net-(U1A-IN)",7:"Net-(U1F-EXPO-CTRL)",8:"Net-(U1F-EXPO-CTRL)",
     9:"Net-(U1C-IN)",10:"GND",11:"-12V",12:"Net-(U1E-Q-CTRL)",13:"Net-(U1E-IN+)",
     14:"Net-(U1D-OUT)",15:"Net-(U1D-CAP)",16:"Net-(U1D-IN)",17:"Net-(U1C-OUT)",
     18:"Net-(U1C-CAP)",19:"Net-(U1C-IN)",20:"+12V"}
STAGES=("C","B","A","D")


def review(xml):
    cov=review_xml(xml)
    if (cov["components"],cov["nets"],cov["contacts"],cov["declared_unit_contacts"])!=(74,48,198,198) or cov["declared_missing_from_xml"] or cov["observed_without_unit_declaration"]:
        raise ValueError("Exact original contact population differs.")
    root=ET.fromstring(xml);parts={p.get("ref"):p for p in root.findall("components/comp")};contacts={k:{} for k in parts}
    for net in root.findall("nets/net"):
        for n in net.findall("node"):contacts[n.get("ref")][n.get("pin")]=net.get("name")
    def mpn(k):return next((v.text for v in parts[k].findall("fields/field") if v.get("name")=="ManufacturerPartNum"),None)
    def expect(k,val,pins,code=None):
        if parts[k].findtext("value")!=val or contacts[k]!={str(i):n for i,n in pins.items()} or (code is not None and mpn(k)!=code):
            raise ValueError("Original critical contact/value differs: "+k)
    expect("U1","SSI2140",SSI,"DAB2140")
    expect("U2","TL074",{1:"CV-RES-BUF",2:"Net-(U2A--)",3:"GND",4:"+12V",5:"GND",
        6:"Net-(U2B--)",7:"CV-FREQ-BUF",8:"Net-(U2C--)",9:"Net-(U2C--)",10:"GND",11:"-12V",
        12:"Net-(U2D-+)",13:"IN-AUDIO-BUF",14:"IN-AUDIO-BUF"},"TL074BCN")
    expect("U3","TL072",{1:"Net-(R24-Pad2)",2:"Net-(U3A--)",3:SSI[14],4:"-12V",
                        5:"GND",6:"Net-(U3B--)",7:"Net-(R21-Pad2)",8:"+12V"},"TL072BCP")
    expect("C7","10U",{1:"IN-AUDIO",2:"Net-(U2D-+)"})
    expect("R1","100K",{1:"IN-AUDIO",2:"GND"})
    expect("R2","36K",{1:"IN-AUDIO-BUF",2:"Net-(R2-Pad2)"})
    expect("R3","24K",{1:"Net-(R2-Pad2)",2:SSI[13]})
    expect("R4","1K",{1:SSI[13],2:"GND"})
    prev="Net-(R2-Pad2)"
    for i,stage in enumerate(STAGES):
        inp=f"Net-(U1{stage}-IN)";out=f"Net-(U1{stage}-OUT)";cap=f"Net-(U1{stage}-CAP)"
        # Physical resistor pin orientation is not inferred from signal direction.
        rin,rg,rf=f"R{5+3*i}", f"R{6+3*i}", f"R{7+3*i}"
        expect(rin,"10K",{1:prev,2:inp})
        expect(rg,"200R",{1:inp,2:"GND"})
        expect(rf,"10K",{1:inp,2:out})
        expect(f"C{8+i}","1N",{1:cap,2:"GND"})
        prev=out
    for ref,val,pins in (
        ("R17","240K",{1:"CV-RES-POT",2:"Net-(U2A--)"}),("R18","200K",{1:"CV-RES-MOD-ATTEN",2:"Net-(U2A--)"}),
        ("R19","100K",{1:"Net-(U2A--)",2:"CV-RES-BUF"}),("R20","100K",{1:"CV-RES-BUF",2:"Net-(U3B--)"}),
        ("R21","100K",{1:"Net-(U3B--)",2:"Net-(R21-Pad2)"}),("R22","20K",{1:"Net-(R21-Pad2)",2:SSI[12]}),
        ("R23","30K",{1:"Net-(U3A--)",2:"GND"}),("R24","160K",{1:"Net-(U3A--)",2:"Net-(R24-Pad2)"}),
        ("R25","1K",{1:"Net-(R24-Pad2)",2:"OUT-AUDIO"}),
        ("R26","100K",{1:"CV-FREQ-POT",2:"Net-(U2B--)"}),("R27","100K",{1:"CV-FREQ-1VOCT",2:"Net-(U2B--)"}),
        ("R28","100K",{1:"CV-FREQ-MOD-ATTEN",2:"Net-(U2B--)"}),("R29","160K",{1:"Net-(R29-Pad1)",2:"Net-(U2B--)"}),
        ("R30","100K",{1:"Net-(U2B--)",2:"CV-FREQ-BUF"}),("R31","33K",{1:"CV-FREQ-BUF",2:"Net-(R31-Pad2)"}),
        ("RV9","10K",{1:"Net-(R29-Pad1)",2:"-12V",3:"-12V"}),("RV10","10K",{1:"Net-(R31-Pad2)",2:"Net-(R31-Pad2)",3:SSI[7]}),
        ("JP1","CV-BUS",{1:"GND",2:"CV-BUS",3:"Net-(J9-CV)"})):
        expect(ref,val,pins)
    for ref,tip,normal in (("J1","IN-AUDIO","GND"),("J3","CV-FREQ-1VOCT","CV-BUS"),("J5","Net-(J5-PadT)","GND"),
                           ("J7","Net-(J7-PadT)","GND"),("J8","OUT-AUDIO","unconnected-(J8-PadTN)")):
        expect(ref,"WQP-PJ398",{"S":"GND","T":tip,"TN":normal})
    if contacts["J12"]!=contacts["J13"] or len(contacts["J12"])!=8:raise ValueError("Original mating connector differs.")
    return {"scope":"original_SSI2140_four_pole_VCF_literal_contact_ledger","coverage":cov,"stage_order":STAGES,
            "ledger":[{"ref":k,"value":p.findtext("value"),"manufacturer_part":mpn(k),"contacts":contacts[k]}for k,p in parts.items()],
            "pinless_components":pinless_inventory(xml),"SSI2140_pin_count":20,"mating_contact_pairs":8,
            "source_R31_nominal_ohm":33000,"author_scaling_variation_unresolved":True,
            "source_certified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


def negatives(xml):
    rows=[]
    for label,ref,pin,target in (("wrong_first_cell","U1","19","GND"),("wrong_Q_control","R22","2","GND"),
        ("wrong_cutoff_trim","RV10","3","GND"),("wrong_cell_feedback","R13","2","GND"),("wrong_output","R25","1","GND"),
        ("wrong_bus_normal","J3","TN","GND"),("wrong_mating","J13","6","GND")):
        r=ET.fromstring(xml);nets=r.findall("nets/net");dest,=[n for n in nets if n.get("name")==target]
        old,node=next((g,n) for g in nets for n in g.findall("node") if (n.get("ref"),n.get("pin"))==(ref,pin))
        old.remove(node);dest.append(node)
        try:review(ET.tostring(r))
        except ValueError as e:rows.append({"control":label,"refused":True,"reason":str(e)})
        else:raise ValueError("Altered original source accepted.")
    return rows


def measure(directory):
    xml,_=export_xml(pinned(directory));r=review(xml);r["negative_controls"]=negatives(xml);return r

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory),indent=2,allow_nan=False))
