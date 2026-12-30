"""Ordinary XML projection must not silently ignore native simulator overrides."""
from contextlib import closing
from http.client import HTTPConnection
from http.server import HTTPServer
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
from threading import Thread
import unittest

from app import ConverterHandler
from circuit2dsp.circuit_graph import to_netlist
from circuit2dsp.kicad_spice import read_kicad_style_spice
from circuit2vult.automatic import convert
from circuit2vult.kicad import KiCadConversionBlocked, read_kicad
from scripts.spice_decks import ac_responses
from test_kicad_import import RC, KICAD


def instance_override(field):
    return RC.replace(b'<libsource part="R"/>', b'<libsource part="R"/>' + field)


class KiCadSimulationOverrideTests(unittest.TestCase):
    def test_instance_and_library_override_forms_refuse(self):
        fixtures = (
            instance_override(b'<fields><field name="Sim.Params">r=100k</field></fields>'),
            instance_override(b'<property name="Sim.Params" value="r=100k"/>'),
            instance_override(b'<property name="  sIm.Params " value="r=100k"/>'),
            instance_override(b'<property name="Spice_Model" value="100k"/>'),
            instance_override(b'<property name="Spice.Model" value="100k"/>'),
            instance_override(b'<property name="Sim.Device" value="C"/>'),
            instance_override(b'<property name="Sim.Pins" value="1=2 2=1"/>'),
            instance_override(b'<fields><field name="Sim.Params" value="">r=100k</field></fields>'),
            instance_override(b'<fields><field name="Sim.Params"><other/></field></fields>'),
            RC.replace(b'<nets>', b'<libparts><libpart part="R"><fields>'
                       b'<field name="Sim.Params">r=100k</field></fields></libpart></libparts><nets>'),
        )
        for xml in fixtures:
            with self.subTest(xml=xml):
                with self.assertRaises(KiCadConversionBlocked) as err:
                    read_kicad(xml)
                self.assertEqual(err.exception.diagnostic["code"], "simulation_override")
                self.assertEqual(err.exception.diagnostic["reference"], "R1")
        reference = to_netlist(read_kicad(RC))
        self.assertEqual(to_netlist(read_kicad(instance_override(
            b'<property name="Sim.Params" value=""/><property name="Description" value="ordinary"/>'
            b'<property name="Sim.Device" value="R"/><property name="Sim.Pins" value="1=1 2=2"/>'
        ))), reference)

    @unittest.skipUnless(shutil.which("kicad-cli"), "KiCad CLI unavailable")
    def test_actual_kicad_spice_export_uses_sim_params_not_xml_value(self):
        source = (KICAD / "rc.kicad_sch").read_text()
        value = '(property "Value" "10k" (at 132.08 83.36 0) (effects (font (size 1.27 1.27))))'
        self.assertEqual(source.count(value), 1)
        modified = source.replace(value, value + '(property "Sim.Params" "r=100k" '
                                  '(at 132.08 83.36 0) (effects (font (size 1.27 1.27)) (hide yes)))')
        stock = source.replace(value, value + '(property "Sim.Device" "R" (at 132.08 83.36 0) '
                               '(effects (font (size 1.27 1.27)) (hide yes)))'
                               '(property "Sim.Pins" "1=1 2=2" (at 132.08 83.36 0) '
                               '(effects (font (size 1.27 1.27)) (hide yes)))')
        with TemporaryDirectory() as tmp:
            work = Path(tmp)
            env = os.environ.copy()
            for key in ("XDG_CACHE_HOME", "XDG_CONFIG_HOME", "XDG_DATA_HOME"):
                target = work/key
                target.mkdir()
                env[key] = str(target)
            circuits = {}
            for name, text in (("plain", source), ("stock", stock), ("override", modified)):
                path = work/(name + ".kicad_sch")
                path.write_text(text)
                for fmt, extension in (("spice", ".cir"), ("kicadxml", ".xml")):
                    out = work/(name + extension)
                    subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", fmt,
                                    "-o", str(out), str(path)], env=env, capture_output=True,
                                   check=True, timeout=30)
                circuits[name] = to_netlist(read_kicad_style_spice((work/(name+".cir")).read_bytes()))
            plain = (work/"plain.xml").read_bytes()
            altered = (work/"override.xml").read_bytes()
            self.assertIn(b"<value>10k</value>", altered)
            self.assertIn(b"r=100k", altered)
            self.assertEqual(to_netlist(read_kicad(plain)), circuits["plain"])
            self.assertIn("r1 in out 100k", circuits["override"])
            self.assertEqual(circuits["stock"], circuits["plain"])
            self.assertEqual(to_netlist(read_kicad((work/"stock.xml").read_bytes())), circuits["plain"])
            measured = ac_responses(circuits, [1000.])
            for name, resistance in (("plain", 10e3), ("override", 100e3)):
                self.assertAlmostEqual(abs(measured[name][0]), 1/math.hypot(1, 2*math.pi*1e3*resistance*100e-9),
                                       places=12)
            with self.assertRaisesRegex(KiCadConversionBlocked, "simulation override"):
                read_kicad(altered)

    @unittest.skipUnless(shutil.which("kicad-cli"), "KiCad CLI unavailable")
    def test_stock_rlc_identity_declarations_preserve_native_export(self):
        source = (KICAD / "series_rlc.kicad_sch").read_text()
        declared = source
        for kind, value, xy in (("R", "300", "132.08 83.36"), ("L", "100m", "167.64 83.36"),
                                ("C", "100n", "188.15 94.98")):
            marker = f'(property "Value" "{value}" (at {xy} 0) (effects (font (size 1.27 1.27))))'
            self.assertEqual(declared.count(marker), 1)
            fields = (f'(property "Sim.Device" "{kind}" (at {xy} 0) '
                      '(effects (font (size 1.27 1.27)) (hide yes)))'
                      f'(property "Sim.Pins" "1=1 2=2" (at {xy} 0) '
                      '(effects (font (size 1.27 1.27)) (hide yes)))')
            declared = declared.replace(marker, marker+fields)
        with TemporaryDirectory() as tmp:
            work = Path(tmp)
            env = os.environ.copy()
            for key in ("XDG_CACHE_HOME", "XDG_CONFIG_HOME", "XDG_DATA_HOME"):
                target = work/key
                target.mkdir()
                env[key] = str(target)
            outputs = {}
            for name, text in (("plain", source), ("declared", declared)):
                path = work/(name + ".kicad_sch")
                path.write_text(text)
                for fmt, extension in (("spice", ".cir"), ("kicadxml", ".xml")):
                    out = work/(name + extension)
                    subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", fmt,
                                    "-o", str(out), str(path)], env=env, capture_output=True,
                                   check=True, timeout=30)
                outputs[name] = ((work/(name+".cir")).read_bytes(),
                                 to_netlist(read_kicad((work/(name+".xml")).read_bytes())))
            self.assertEqual(outputs["plain"], outputs["declared"])

    def test_cli_does_not_write_artifacts(self):
        xml = instance_override(b'<property name="Sim.Params" value="r=100k"/>')
        with TemporaryDirectory() as tmp:
            path, destination = Path(tmp)/"source.xml", Path(tmp)/"out"
            path.write_bytes(xml)
            with self.assertRaisesRegex(ValueError, "simulation override"):
                convert(path, destination)
            self.assertFalse(destination.exists())
    def test_http_preserves_inspection_but_does_not_export(self):
        xml = instance_override(b'<property name="Sim.Params" value="r=100k"/>')
        server = HTTPServer(("127.0.0.1", 0), ConverterHandler)
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            for mount in ("", "/circuit2vult"):
                with self.subTest(mount=mount), closing(
                    HTTPConnection("127.0.0.1", server.server_port, timeout=10)
                ) as conn:
                    conn.request("POST", mount + "/circuit-graph", xml,
                                 {"Content-Type": "application/vnd.kicad.netlist+xml"})
                    reply = conn.getresponse()
                    body = json.loads(reply.read())
                    self.assertEqual(reply.status, 200)
                    self.assertEqual(set(body), {"native_topology","message","native_diagnostic"})
                    self.assertEqual(body["native_diagnostic"]["code"],"simulation_override")
                    self.assertEqual(body["native_diagnostic"]["reference"],"R1")
                    self.assertIn("previous circuit remains active",body["message"])
        finally:
            server.shutdown()
            server.server_close()
            thread.join()
