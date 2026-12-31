"""Report uploaded native KiCad connectivity separately from DSP support."""

from hashlib import sha256
from http.client import HTTPConnection
from http.server import HTTPServer
import json
import shutil
from xml.etree import ElementTree as ET
from pathlib import Path
from threading import Thread
import unittest
from unittest.mock import patch

from app import ConverterHandler
from test_kicad_hierarchy import XML as HIERARCHY_XML
from test_kicad_import import MALFORMED_RC_SCALARS, RC


class HttpKiCadTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        server = HTTPServer(("127.0.0.1", 0), ConverterHandler)
        cls.address = server.server_address
        cls.addClassCleanup(server.server_close)
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        cls.addClassCleanup(thread.join)
        cls.addClassCleanup(server.shutdown)

    def upload(self, xml, status, path="/circuit2vult/circuit-graph",
               mime="application/vnd.kicad.netlist+xml"):
        connection = HTTPConnection(*self.address, timeout=10)
        self.addCleanup(connection.close)
        connection.request("POST", path, xml,
                           {"Content-Type": mime})
        response = connection.getresponse()
        data = response.read()
        self.assertEqual(response.status, status, data)
        self.assertEqual(response.getheader("Cache-Control"), "no-store")
        return data

    def test_declared_empty_child_warns_without_replacing_the_circuit(self):
        extra_sheet = b'<sheet name="/Unpopulated/" tstamps="/12345670/"/>'
        with_empty_child = HIERARCHY_XML.replace(b"</design>", extra_sheet + b"</design>")
        for mount in ("", "/circuit2vult"):
            with self.subTest(mount=mount):
                def report(data):
                    value = json.loads(self.upload(data, 200, mount + "/circuit-graph"))
                    self.assertEqual(set(value), {"native_topology", "message"})
                    self.assertEqual(value["native_topology"]["source_sha256"], sha256(data).hexdigest())
                    self.assertIn("No DSP model was generated", value["message"])
                    return value

                full = report(HIERARCHY_XML)
                self.assertNotIn("no components", full["message"])
                self.assertEqual(full["native_topology"]["declared_pin_contacts"], 4)
                self.assertEqual(full["native_topology"]["absent_declared_pin_contacts"], 0)
                self.assertFalse(full["native_topology"]["original_inventory_verified"])
                self.assertIn("Original source file inventory is not verified", full["message"])
                omitted = report(HIERARCHY_XML.replace(b'<node ref="R2" pin="1"/>', b""))
                self.assertEqual(omitted["native_topology"]["declared_pin_contacts"], 4)
                self.assertEqual(omitted["native_topology"]["pin_contacts"], 3)
                self.assertEqual(omitted["native_topology"]["absent_declared_pin_contacts"], 1)
                self.assertFalse(omitted["native_topology"]["original_inventory_verified"])
                self.assertIn("1 declared pin contacts are absent", omitted["message"])
                incomplete = report(with_empty_child)
                self.assertEqual(incomplete["native_topology"]["sheets"], 4)
                self.assertRegex(incomplete["message"], "1 declared child sheet.*no components")
                self.assertIn("export again", incomplete["message"])

    def test_disconnected_kicad_counts_are_not_reported_as_connected(self):
        drawing = ET.fromstring(RC)
        nets = drawing.find("./nets")
        contacts = nets.findall("net/node")
        nets.clear()
        for index, contact in enumerate(contacts, 1):
            ET.SubElement(nets, "net", code=str(index), name=f"isolated_{index}").append(contact)
        disconnected = ET.tostring(drawing)
        for mount in ("", "/circuit2vult"):
            route = mount + "/circuit-graph"
            with self.subTest(mount=mount):
                with patch("app.inspect_attenuator", side_effect=AssertionError("No model preflight")):
                    result = json.loads(self.upload(disconnected, 200, route))
                self.assertEqual(set(result), {"native_topology", "message"})
                self.assertEqual(result["native_topology"]["nets"], len(contacts))
                self.assertEqual(result["native_topology"]["source_sha256"], sha256(disconnected).hexdigest())
                self.assertIn("No two pin contacts share a net", result["message"])
                self.assertIn("previous circuit remains active", result["message"])
                followup = json.loads(self.upload(RC, 200, route))
                self.assertIn("graph", followup)
                self.assertIn("r1 in out 10k", followup["netlist"])

    def test_supported_upload_reports_same_bytes_and_loadable_graph(self):
        with patch("app.subprocess.run", side_effect=AssertionError("Do not invoke KiCad or helpers")):
            result = json.loads(self.upload(RC, 200))
        self.assertEqual(result["native_topology"], {
            "components": 2, "nets": 3, "pin_contacts": 4, "source_sha256": sha256(RC).hexdigest(),
        })
        self.assertIn("r1 in out 10k", result["netlist"])
        self.assertEqual(result["graph"]["components"][0]["origin"]["pin_nets"],
                         {"1": "/OUT", "2": "/GND"})

    def test_malformed_scalars_stay_topology_only_on_both_mounts(self):
        for mount in ("", "/circuit2vult"):
            graph_route = mount + "/circuit-graph"
            export_route = mount + "/convert"
            with self.subTest(mount=mount):
                clean = json.loads(self.upload(RC, 200, graph_route))
                self.assertIn("graph", clean)
                self.assertIn("r1 in out 10k", clean["netlist"])
                self.assertIn(b"fun filter_sample", self.upload(
                    clean["netlist"].encode(), 200, export_route, "text/plain"))
                self.assertIn(b"before exporting DSP", self.upload(RC, 422, export_route))
                with patch("app.analyze_graph", side_effect=AssertionError("No projection for malformed scalar")):
                    for xml, code, message in MALFORMED_RC_SCALARS:
                        body = json.loads(self.upload(xml, 200, graph_route))
                        self.assertEqual(set(body), {"native_topology", "message", "native_diagnostic"})
                        self.assertEqual(body["native_topology"]["source_sha256"], sha256(xml).hexdigest())
                        self.assertEqual(body["native_diagnostic"]["code"], code)
                        self.assertIn(message, body["message"])
                        self.assertEqual(body["native_diagnostic"]["reference"], "R1")
                        self.assertIn("previous circuit remains active", body["message"])
                        self.assertIn(b"before exporting DSP", self.upload(xml, 422, export_route))

    @unittest.skipUnless(shutil.which("kicad-cli"), "requires KiCad CLI")
    def test_extra_amplifier_supply_is_topology_only(self):
        from circuit2vult.kicad import export_xml
        root = Path(__file__).resolve().parents[1]
        original = export_xml((root / "fixtures/kicad/sallen_key.kicad_sch").read_bytes())
        mutant = ET.fromstring(original)
        pins = mutant.find("libparts/libpart[@lib='Fixture'][@part='IdealOpAmp']/pins")
        ET.SubElement(pins, "pin", {"num": "4", "type": "power_in", "name": "V+"})
        mutated = ET.tostring(mutant)
        for mount in ("", "/circuit2vult"):
            with self.subTest(mount=mount):
                graph = json.loads(self.upload(original, 200, mount + "/circuit-graph"))
                self.assertIn("netlist", graph)
                blocked = json.loads(self.upload(mutated, 200, mount + "/circuit-graph"))
                self.assertEqual(set(blocked), {"native_topology", "message", "native_diagnostic"})
                self.assertEqual(blocked["native_topology"]["source_sha256"], sha256(mutated).hexdigest())
                self.assertEqual(blocked["native_diagnostic"]["code"], "unsupported_ideal_amplifier_pins")
                message = blocked["message"]
                self.assertIn("O1 declares a supply pin", message)
                self.assertIn("No DSP model was generated.", message)
                self.assertIn("Do not remove supply pins to force conversion.", message)
                self.assertIn("previous circuit remains active", message)
                self.assertIn(blocked["native_diagnostic"]["detail"], message)
                for route in ("/convert", "/analyze", "/netlist"):
                    self.assertIn(b"before exporting DSP", self.upload(mutated, 422, mount + route))

    def test_native_annotated_drive_matches_spice_export(self):
        from circuit2vult.drive_upload import drive_artifacts
        root = Path(__file__).resolve().parents[1]/"fixtures"
        xml = (root/"kicad/diode_drive.xml").read_bytes()
        spice = drive_artifacts((root/"factory/antiparallel-drive.cir").read_bytes())
        with patch("app.subprocess.run", side_effect=AssertionError("Do not execute uploaded exports")):
            result = json.loads(self.upload(xml, 200))
        self.assertEqual(result["source_sha256"], sha256(xml).hexdigest())
        self.assertEqual(result["translated_netlist_sha256"], sha256(result["translated_netlist"].encode()).hexdigest())
        self.assertEqual(result["native_pin_nets"]["D1"], {"1": "/GND", "2": "/OUT"})
        self.assertEqual(result["native_pin_nets"]["D2"], {"1": "/OUT", "2": "/GND"})
        self.assertEqual(result["native_topology"]["pin_contacts"], 6)
        for key in ("c_sha256", "wav_sha256", "dry_wav_sha256"):
            self.assertEqual(result[key], spice[key])
        for bad in (
                xml.replace(b">1.8</field>", b">1.5</field>", 1),
                xml.replace(b"<fields>", b'<fields><field name="Sim.Library">other.lib</field>', 1),
                xml.replace(b'pinfunction="A_2"', b'pinfunction="K_2"', 1),
        ):
            refused = json.loads(self.upload(bad, 200))
            self.assertIn("previous circuit remains active",refused["message"])
            self.assertNotIn("wav",refused)
            self.assertNotIn("translated_netlist",refused)

    def test_read_only_report_for_valid_unsupported_topology(self):
        xml = RC.replace(b"C1", b"J1").replace(b'part="C"', b'part="Conn_01x02"')
        result = json.loads(self.upload(xml, 200))
        self.assertEqual(result["native_topology"]["pin_contacts"], 4)
        self.assertEqual(result["native_topology"]["source_sha256"], sha256(xml).hexdigest())
        self.assertIn("previous circuit remains active", result["message"])
        for key in ("netlist", "graph", "source", "kernel"):
            self.assertNotIn(key, result)

    def test_diagnostics_are_tied_to_observed_pin_net_value_and_model(self):
        pin = b'<node ref="R1" pin="2" pintype="passive"/>'
        single_contact = b'<net name="/UNFINISHED">' + pin + b'</net>'
        open_net = RC.replace(pin, b'').replace(b'</nets>', single_contact + b'</nets>')
        cases = (
            (RC.replace(pin, b''), "missing_pin_contact", {"reference":"R1", "pins":["2"]}, "R1.2"),
            (open_net, "open_internal_net", {"net":"/UNFINISHED", "contact":"R1.2"}, "/UNFINISHED"),
            (RC.replace(b"<value>10k</value>", b"<value/>"), "missing_value",
             {"reference":"R1", "expected_component":"R"}, "BOM"),
            (RC.replace(b"10k", b"10mH"), "invalid_value",
             {"reference":"R1", "expected_component":"R"}, "matching KiCad unit"),
            (RC.replace(b"R1", b"U1").replace(b'part="R"', b'part="OpAmp"'),
             "unsupported_model", {"reference":"U1"}, "U1"),
        )
        with patch("app.analyze_graph", side_effect=AssertionError("No projection for blocked XML")):
            for xml, code, evidence, visible in cases:
                with self.subTest(code=code):
                    result = json.loads(self.upload(xml, 200))
                    issue = result["native_diagnostic"]
                    self.assertEqual(issue["code"], code)
                    self.assertEqual({key:issue[key] for key in evidence}, evidence)
                    self.assertEqual(result["native_topology"]["source_sha256"], sha256(xml).hexdigest())
                    self.assertIn(visible, result["message"])
                    self.assertIn(issue["next_step"], result["message"])
                    self.assertEqual("No two pin contacts share a net" in result["message"],
                                     code in {"missing_pin_contact", "open_internal_net"})
                    self.assertIn("previous circuit remains active", result["message"])
                    self.assertEqual(set(result), {"native_topology", "message", "native_diagnostic"})

    def test_explicit_simulation_exclusion_does_not_project_or_replace_circuit(self):
        resistor = b"<value>10k</value>"
        flags = (
            RC.replace(resistor, resistor + b'<property name="exclude_from_sim"/>'),
            RC.replace(resistor, resistor + b'<fields><field name="Exclude_From_Sim">yes</field></fields>'),
            RC.replace(resistor, resistor + b'<property name="exclude_from_sim" value="false">yes</property>'),
            RC.replace(b"</components>", b'</components><libparts><libpart part="R">'
                       b'<property name="exclude_from_sim" value="true"/></libpart></libparts>'),
        )
        for mount in ("", "/circuit2vult"):
            route = mount + "/circuit-graph"
            with patch("app.analyze_graph", side_effect=AssertionError("No projection for excluded parts")):
                for data in flags:
                    with self.subTest(mount=mount, data=data):
                        body = json.loads(self.upload(data, 200, route))
                        self.assertEqual(set(body), {"native_topology", "message", "native_diagnostic"})
                        self.assertEqual(body["native_topology"]["source_sha256"], sha256(data).hexdigest())
                        issue = body["native_diagnostic"]
                        self.assertEqual((issue["code"], issue["reference"]), ("simulation_exclusion", "R1"))
                        self.assertIn("previous circuit remains active", body["message"])
            plain = json.loads(self.upload(RC, 200, route))
            for no in (b"no", b"false", b"0"):
                native = RC.replace(resistor, resistor + b'<property name="exclude_from_sim" value="' + no + b'"/>')
                self.assertEqual(json.loads(self.upload(native, 200, route))["netlist"], plain["netlist"])

    def test_reports_exact_stock_passive_placeholder_labels_without_projection(self):
        stock = (RC.replace(b'part="C"', b'lib="Device" part="C"')
                 .replace(b'part="R"', b'lib="Device" part="R"')
                 .replace(b">100n<", b">C<").replace(b">10k<", b">R<"))
        cases = (
            (stock, ["C1", "R1"]),
            (stock.replace(b">C<", b">10mH<"), []),
            (stock.replace(b">C<", b">c<"), []),
            (stock.replace(b'lib="Device" part="C"', b'lib="Custom" part="C"'), []),
            (stock.replace(b">R<", b">r<"), ["C1"]),
            (stock.replace(b'lib="Device" part="R"', b'lib="Custom" part="R"'), ["C1"]),
            (stock.replace(b"<value>R</value>", b'<value>R</value><property name="dnp"/>'), ["C1"]),
            (stock.replace(b"<value>R</value>", b'<value>R</value><property name="Sim.Model"/>'), ["C1"]),
        )
        with patch("app.analyze_graph", side_effect=AssertionError("No projection for placeholders")):
            for xml, expected in cases:
                with self.subTest(expected=expected, xml=xml):
                    body = json.loads(self.upload(xml, 200))
                    self.assertEqual(set(body), {"native_topology", "message", "native_diagnostic"})
                    self.assertEqual(body["native_topology"]["source_sha256"], sha256(xml).hexdigest())
                    issue = body["native_diagnostic"]
                    self.assertEqual((issue["code"], issue["reference"]), ("invalid_value", "C1"))
                    self.assertIn(issue["next_step"], body["message"])
                    if expected:
                        self.assertEqual(issue["placeholder_values"],
                                         [{"reference": ref, "literal": ref[0]} for ref in expected])
                        self.assertEqual(issue["placeholder_value_count"], len(expected))
                        self.assertIn("Other component models may still block conversion", body["message"])
                    else:
                        self.assertNotIn("placeholder_values", issue)

    def test_limits_placeholder_labels_without_losing_the_count(self):
        stock = (RC.replace(b'part="C"', b'lib="Device" part="C"')
                 .replace(b">100n<", b">C<"))
        extra = b"".join(
            f'<comp ref="R{i}"><value>R</value><libsource lib="Device" part="R"/></comp>'.encode()
            for i in range(11, 1, -1)
        )
        stock = stock.replace(b"</components>", extra + b"</components>")
        body = json.loads(self.upload(stock, 200))
        issue = body["native_diagnostic"]
        self.assertEqual(issue["placeholder_value_count"], 11)
        self.assertEqual([part["reference"] for part in issue["placeholder_values"]],
                         ["C1", "R2", "R3", "R4", "R5", "R6", "R7", "R8"])
        self.assertIn("and 3 more", body["message"])

    def test_physical_timer_pair_is_inspection_only_with_first_error_preserved(self):
        fixture = Path(__file__).resolve().parents[1]/"fixtures/kicad/physical_timer_diagnostic.xml"
        xml = fixture.read_bytes()
        with patch("app.analyze_graph", side_effect=AssertionError("No projection for physical timers")):
            result = json.loads(self.upload(xml, 200))
        issue = result["native_diagnostic"]
        self.assertEqual(issue["code"], "physical_timer_model_required")
        self.assertEqual((issue["output_ref"], issue["trigger_ref"], issue["net"]), ("U4", "U8", "/Q-TR"))
        self.assertEqual(issue["cause"]["code"], "unsupported_model")
        self.assertEqual(issue["cause"]["reference"], "C1")
        self.assertIn(issue["cause"]["detail"], result["message"])
        self.assertIn("previous circuit remains active", result["message"])
        self.assertLess(result["message"].index("U4.3"), result["message"].index("C1"))
        self.assertEqual(result["native_topology"]["source_sha256"], sha256(xml).hexdigest())
        self.assertEqual(set(result), {"native_topology", "message", "native_diagnostic"})

    def test_timer_report_names_missing_stock_lm324_power_contacts(self):
        xml = (Path(__file__).resolve().parents[1] /
               "fixtures/kicad/physical_timer_diagnostic.xml").read_bytes()
        root = ET.fromstring(xml)
        part = ET.SubElement(root.find("components"), "comp", ref="U9")
        ET.SubElement(part, "value").text = "LM324"
        ET.SubElement(part, "libsource", lib="Amplifier_Operational", part="LM324")
        library = ET.SubElement(root.find("libparts"), "libpart",
                                lib="Amplifier_Operational", part="LM324")
        pins = ET.SubElement(library, "pins")
        for n, name, kind in (("4", "V+", "power_in"), ("11", "V-", "power_in"),
                              ("7", "", "output")):
            ET.SubElement(pins, "pin", num=n, name=name, type=kind)
        output = ET.SubElement(root.find("nets"), "net", name="/BUFFER")
        ET.SubElement(output, "node", ref="U9", pin="7", pintype="output")
        for mount in ("", "/circuit2vult"):
            with self.subTest(mount=mount):
                result = json.loads(self.upload(ET.tostring(root), 200, mount + "/circuit-graph"))
                self.assertEqual(result["native_diagnostic"]["missing_power_contacts"],
                                 [{"reference": "U9", "pins": ["4", "11"]}])
                self.assertIn("U9.4, U9.11", result["message"])
                self.assertIn("exported nets", result["message"])
                self.assertEqual(set(result), {"native_topology", "message", "native_diagnostic"})
                self.upload(ET.tostring(root), 422, mount + "/convert")
        for mutation in ("both_present", "only_one_present", "unverified_symbol", "no_signal"):
            copy = ET.fromstring(ET.tostring(root))
            if mutation in ("both_present", "only_one_present"):
                selected = ("4", "11") if mutation == "both_present" else ("4",)
                for n in selected:
                    net = ET.SubElement(copy.find("nets"), "net", name="/SUPPLY_" + n)
                    ET.SubElement(net, "node", ref="U9", pin=n, pintype="power_in")
            elif mutation == "unverified_symbol":
                copy.find('components/comp[@ref="U9"]/libsource').set("lib", "Custom")
            else:
                copy.find("nets").remove(copy.find('nets/net[@name="/BUFFER"]'))
            result = json.loads(self.upload(ET.tostring(copy), 200))
            with self.subTest(mutation=mutation):
                if mutation == "only_one_present":
                    self.assertEqual(result["native_diagnostic"]["missing_power_contacts"],
                                     [{"reference": "U9", "pins": ["11"]}])
                else:
                    self.assertNotIn("missing_power_contacts", result["native_diagnostic"])
                self.assertNotIn("netlist", result)

    def test_timer_diagnostic_requires_corroborating_roles_and_net(self):
        fixture = Path(__file__).resolve().parents[1]/"fixtures/kicad/physical_timer_diagnostic.xml"
        original = fixture.read_bytes()
        for old, new in (
            (b'pinfunction="TR_2"', b'pinfunction="THR_2"'),
            (b'name="Q" type="output"', b'name="Q" type="passive"'),
            (b'<node ref="U8" pin="2"', b'</net><net name="/OTHER"><node ref="U8" pin="2"'),
            (b'lib="Timer" part="LM555xN"/></comp>', b'lib="Custom" part="LM555xN"/></comp>'),
            (b'<value>LM555xN</value>', b'<value>LM555xN</value><property name="dnp"/>'),
        ):
            with self.subTest(old=old):
                xml = original.replace(old, new, 1)
                self.assertNotEqual(xml, original)
                result = json.loads(self.upload(xml, 200))
                self.assertEqual(result["native_diagnostic"]["code"], "unsupported_model")
                self.assertEqual(result["native_diagnostic"]["reference"], "C1")
                self.assertEqual(set(result), {"native_topology", "message", "native_diagnostic"})

    def test_reject_bad_structure_and_forbidden_declarations(self):
        for xml in (
            RC.replace(b"</design>", b'<sheet number="2"/></design>'),
            RC.replace(b"<export>", b"<not-kicad>"),
            RC.replace(b'ref="C1"', b'ref="MISSING"', 1),
            RC.replace(b'<node ref="R1" pin="2" pintype="passive"/>',
                       b'<node ref="R1" pin="1" pintype="passive"/>'),
            RC.replace(b'<comp ref="R1">', b'<comp ref="C1">'),
            RC.replace(b'name="/OUT"', b'name="/IN"'),
            b'<!DOCTYPE export>' + RC,
            b'<!ENTITY name "value">' + RC,
            RC[:-4],
        ):
            with self.subTest(xml=xml):
                self.assertNotIn(b"native_topology", self.upload(xml, 422))
