"""Independent synthetic controls; no native author export or pin numbering claim."""
from unittest import TestCase
from scripts.inspect_diptrace_schematic_xml import inspect
from defusedxml.common import DefusedXmlException

FIX=b'''<Source Type="DipTrace-Schematic" Version="synthetic" Units="mm">
<Library Type="DipTrace-ComponentLibrary"/>
<Schematic><SheetSettings><Sheets><Sheet><Id>0</Id><Name>Synthetic</Name></Sheet></Sheets></SheetSettings>
<Components>
<Part Id="0" UpdateId="10" Sheet="0" ComponentPart="0" ComponentStyle="A"><RefDes>J1</RefDes><Pins><Pin NetId="0"/><Pin NetId="-1" NotConnected="Y"/><Pin NetId="-1"/></Pins></Part>
<Part Id="1" UpdateId="11" Sheet="0" ComponentPart="0" ComponentStyle="B"><RefDes>R1</RefDes><Pins><Pin NetId="0"/><Pin NetId="1"/></Pins></Part>
<Part Id="2" UpdateId="12" Sheet="0" ComponentPart="0" ComponentStyle="C"><RefDes>R2</RefDes><Pins><Pin NetId="1"/></Pins></Part>
</Components><Nets>
<Net Id="0"><Name>conditional</Name><Pins><Item Part="0" Pin="0"/><Item Part="1" Pin="0"/></Pins></Net>
<Net Id="1"><Name>return</Name><Pins><Item Part="1" Pin="1"/><Item Part="2" Pin="0"/></Pins></Net>
</Nets></Schematic></Source>'''
class DipTraceReviewTest(TestCase):
    def test_synthetic_membership_and_nc(self):
        r=inspect(FIX)
        self.assertEqual((r["part_count"],r["net_count"],r["connected_positional_pin_count"]),(3,2,4))
        self.assertEqual(r["explicit_NC_positional_pins"],[(0,1)])
        self.assertEqual(r["unmarked_unconnected_positional_pins"],[(0,2)])
        self.assertFalse(r["physical_numbered_pin_mapping_qualified"])
        self.assertFalse(r["source_DCH_provenance_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_mutations_refused(self):
        for a,b in ((b'Part Id="1"',b'Part Id="8"'),(b'Net Id="1"',b'Net Id="3"'),
                    (b'Part="0" Pin="0"',b'Part="0" Pin="1"'),(b'Part="2" Pin="0"',b'Part="2" Pin="99"'),
                    (b'Part="1" Pin="1"',b'Part="1" Pin="0"'),(b'NetId="-1" NotConnected="Y"',b'NetId="0" NotConnected="Y"'),
                    (b'Sheet="0"',b'Sheet="9"'),(b'<Components>',b'<Components ImpMode="Edit">'),
                    (b'<Net Id="0">',b'<Net Id="0" Enabled="N">')):
            with self.subTest(mutation=b),self.assertRaises(ValueError):inspect(FIX.replace(a,b,1))
    def test_entity_refusal(self):
        with self.assertRaises(DefusedXmlException):inspect(b'<!DOCTYPE x [<!ENTITY a "x">]>'+FIX)
