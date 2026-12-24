"""Typed unloaded boundaries on an authored KiCad XML low-pass circuit."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from circuit2vult.automatic import convert
from circuit2vult.kicad import read_kicad
from scripts.report_rc_fidelity import errors, impulse
from scripts.spice_decks import ac_responses
from test_kicad_import import RC

AUTHORED = (RC.replace(b"100n", b"47n").replace(b"10k", b"6k8")
    .replace(b'<libsource part="', b'<libsource lib="Device" part="')
    .replace(b"</components>", b"""
  <comp ref="J1"><value>VIN</value><libsource lib="Connector" part="Conn_01x01_Pin"/>
    <fields><field name="C2D.PassiveBoundary">IN</field></fields></comp>
  <comp ref="TP1"><value>VOUT</value><libsource lib="Connector" part="TestPoint"/>
    <fields><field name="C2D.PassiveBoundary">OUT</field></fields></comp>
</components>
<libparts>
  <libpart lib="Connector" part="Conn_01x01_Pin">
    <pins><pin num="1" name="Pin_1" type="passive"/></pins></libpart>
  <libpart lib="Connector" part="TestPoint">
    <pins><pin num="1" name="1" type="passive"/></pins></libpart>
  <libpart lib="Device" part="R">
    <pins><pin num="1" type="passive"/><pin num="2" type="passive"/></pins></libpart>
  <libpart lib="Device" part="C">
    <pins><pin num="1" type="passive"/><pin num="2" type="passive"/></pins></libpart>
</libparts>""")
    .replace(b'<net name="/IN">', b'<net name="/VIN"><node ref="J1" pin="1" pintype="passive" pinfunction="Pin_1_1"/>')
    .replace(b'<net name="/OUT">', b'<net name="/VOUT"><node ref="TP1" pin="1" pintype="passive" pinfunction="1_1"/>'))
# Independently transcribed, with no marker modeled as a load.
REFERENCE = ".netlist\nR1 in out 6800\nC1 out 0 0.000000047\n.end\n"


class KiCadPassiveBoundary(unittest.TestCase):
    def test_retains_verified_contacts_without_fabricating_devices(self):
        graph = read_kicad(AUTHORED)
        self.assertEqual([part["id"] for part in graph["components"]], ["c1", "r1"])
        self.assertEqual(graph["native_ports"]["source_sha256"], sha256(AUTHORED).hexdigest())
        self.assertEqual(graph["native_passive_boundaries"], {
            "in": {"reference": "J1", "pin": "1", "net": "/VIN",
                   "symbol": "Connector:Conn_01x01_Pin", "assumption": "unloaded"},
            "out": {"reference": "TP1", "pin": "1", "net": "/VOUT",
                    "symbol": "Connector:TestPoint", "assumption": "unloaded"},
        })

    def test_fails_closed_on_unsupported_or_ambiguous_contact(self):
        for data in (
            AUTHORED.replace(b'C2D.PassiveBoundary', b'Description'),
            AUTHORED.replace(b'Pin_1_1', b'Pin_2'),
            AUTHORED.replace(b'<pin num="1" name="1" type="passive"/>',
                             b'<pin num="2" name="2" type="passive"/>'),
            AUTHORED.replace(b'Pin_1" type="passive"', b'Pin_1" type="power_in"'),
            AUTHORED.replace(b'/VIN"', b'/VCC"'),
            AUTHORED.replace(b'/VOUT"', b'/VIN"'),
            AUTHORED.replace(b'>OUT</field>', b'>IN</field>'),
            AUTHORED.replace(b'<value>VOUT</value>', b'<value>VIN</value>'),
            AUTHORED.replace(b'<node ref="TP1" pin="1" pintype="passive" pinfunction="1_1"/>', b''),
            AUTHORED.replace(b'</comp>\n</components>', b'<property name="dnp"/></comp>\n</components>'),
            AUTHORED.replace(b'</fields></comp>', b'<field name="Sim.Model">50ohm</field></fields></comp>'),
            AUTHORED.replace(b'</fields></comp>', b'<field name="exclude_from_sim">yes</field></fields></comp>'),
            AUTHORED.replace(b'</comp>\n</components>', b'<property name="exclude_from_sim"/></comp>\n</components>'),
            AUTHORED.replace(b'<node ref="R1" pin="1" pintype="passive"/>', b''),
        ):
            with self.subTest(data=data), self.assertRaises(ValueError):
                read_kicad(data)
        with self.assertRaises(ValueError):
            read_kicad(AUTHORED, port_bindings={"in": "/VOUT", "out": "/VIN", "return": "/GND"})

    def test_blocks_disagreeing_device_library_pins_and_role_lookalikes(self):
        for extra in (
            b'<pin num="1" type="power_in"/><pin num="2" type="passive"/>',
            b'<pin num="1" type="passive"/><pin num="2" type="passive"/><pin num="3" type="input"/>',
        ):
            changed = AUTHORED.replace(
                b'<pin num="1" type="passive"/><pin num="2" type="passive"/>', extra, 1)
            with self.assertRaisesRegex(ValueError, "two-passive-pin library"):
                read_kicad(changed)
        with self.assertRaisesRegex(ValueError, "uppercase"):
            read_kicad(AUTHORED.replace(b'/VIN"', b'/vin"'))

    def test_compiles_and_matches_independent_ngspice_reference(self):
        with TemporaryDirectory() as directory:
            work = Path(directory)
            native = work / "annotated.xml"
            reference = work / "ideal-rc.cir"
            native.write_bytes(AUTHORED)
            reference.write_text(REFERENCE)
            result = convert(native, work / "output", reference)
            self.assertEqual(result["status"], "passed")
            self.assertEqual(result["reference"]["status"], "matched")
            signal, _ = impulse((work / "output/Circuit.vult").read_text())
            hz = np.geomspace(20, 20000, 64)
            actual = np.exp(-2j * np.pi * hz[:, None] * np.arange(len(signal)) / 48000) @ signal
            mapped_hz = 48000 / np.pi * np.tan(np.pi * hz / 48000)
            wrong = REFERENCE.replace("6800", "680")
            references = ac_responses({"nominal": REFERENCE, "wrong": wrong}, mapped_hz)
            e = errors(actual, np.asarray(references["nominal"]))
            self.assertLess(e["max_gain_db"], 1e-4, e)
            self.assertLess(e["max_phase_deg"], 1e-3, e)
            self.assertGreater(errors(actual, np.asarray(references["wrong"]))["max_gain_db"], 10)
