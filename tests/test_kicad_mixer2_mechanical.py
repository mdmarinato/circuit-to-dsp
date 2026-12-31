import json
from pathlib import Path
from unittest import TestCase
from xml.etree import ElementTree as ET
from circuit2vult.kicad_hierarchy import inspect_hierarchy_with_coverage
from test_kicad_hierarchy import XML

ROOT=Path(__file__).resolve().parents[1]
HARDWARE=(
    ("-lmp-synth","HW_Screw_M3x0.50x6","HW_Screw_M3x0.50x6",None,"exclude_from_board"),
    ("-lmp-synth","HW_Standoff_F-F_11mm_M3x0.50","HW_Standoff_F-F_11mm_M3x0.50",None,"exclude_from_board"),
    ("-lmp-holes","MountingHole_PCB_M3","MountingHole_M3","-lmp-holes:MountingHole_PCB_3.2mm_M3","exclude_from_bom"),
)


def fixture():
    r=ET.fromstring(XML);libraries=ET.SubElement(r,"libparts")
    for i,(lib,name,value,footprint,flag) in enumerate(HARDWARE,1):
        c=ET.SubElement(r.find("components"),"comp",ref=f"H{i}")
        ET.SubElement(c,"value").text=value
        if footprint is not None:ET.SubElement(c,"footprint").text=footprint
        ET.SubElement(c,"property",name=flag)
        ET.SubElement(c,"sheetpath",names="/",tstamps="/")
        ET.SubElement(c,"libsource",lib=lib,part=name)
        ET.SubElement(ET.SubElement(ET.SubElement(c,"units"),"unit",name="A"),"pins")
        l=ET.SubElement(libraries,"libpart",lib=lib,part=name);f=ET.SubElement(l,"fields")
        for n,v in (("Reference","H"),("Value",name),("Footprint",footprint)):
            ET.SubElement(f,"field",name=n).text=v
    return r


class Mixer2MechanicalTests(TestCase):
    def test_known_hardware_has_zero_contacts(self):
        _,r=inspect_hierarchy_with_coverage(ET.tostring(fixture()))
        self.assertEqual(r["components"],5)
        self.assertEqual(r["declared_contact_count"],4)
        self.assertEqual(r["observed_contact_count"],4)
        self.assertEqual(r["pinless_component_refs"],["H1","H2","H3"])
        self.assertFalse(r["source_certified"])

    def test_no_generic_pinless_waiver(self):
        for name in ("flag","footprint","duplicate_flag","libpin","contact","identity","duplicate_lib","reference","instance_value","lib_value"):
            r=fixture();s=r.find("components/comp[@ref='H1']");h=r.find("components/comp[@ref='H3']")
            lib=r.find("libparts/libpart[@part='HW_Screw_M3x0.50x6']")
            if name=="flag":s.remove(s.find("property"))
            elif name=="footprint":h.find("footprint").text="Wrong:Pad"
            elif name=="duplicate_flag":ET.SubElement(s,"property",name="exclude_from_bom")
            elif name=="libpin":ET.SubElement(ET.SubElement(lib,"pins"),"pin",num="1")
            elif name=="contact":ET.SubElement(r.find("nets/net"),"node",ref="H1",pin="1")
            elif name=="identity":s.find("libsource").set("part","Unknown")
            elif name=="duplicate_lib":r.find("libparts").append(ET.fromstring(ET.tostring(lib)))
            elif name=="reference":s.set("ref","R8")
            elif name=="instance_value":s.find("value").text="Wrong"
            else:lib.find('fields/field[@name="Value"]').text="Wrong"
            with self.subTest(name=name),self.assertRaises(ValueError):inspect_hierarchy_with_coverage(ET.tostring(r))

    def test_actual_original_replay_preserves_board_refusal(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-mixer2-mechanical-257.json").read_text())
        c=r["coverage"]
        self.assertEqual((c["components"],c["net_count"],c["declared_contact_count"],c["observed_contact_count"]),(82,44,226,226))
        self.assertEqual(len(c["pinless_component_refs"]),11)
        self.assertTrue(c["all_declared_contacts_represented"])
        self.assertFalse(c["source_certified"])
        self.assertEqual(r["board_refusal"],{"status":"refused","reason":"Anonymous electrical board pad."})
        self.assertEqual(len(r["negative_controls"]),6)
        self.assertTrue(all(v["refused"] for v in r["negative_controls"]))
        self.assertFalse(r["whole_circuit_DSP_qualified"])
