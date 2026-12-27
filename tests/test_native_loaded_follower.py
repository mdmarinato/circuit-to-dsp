"""Owned one-channel loaded buffer, not a BMC037 netlist or device model."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from circuit2dsp.opamp import DominantPole
from circuit2vult.automatic import convert
from scripts.report_rc_fidelity import errors, impulse
from scripts.spice_decks import ac_responses

XML = """<export version="E">
<design><sheet number="1" name="/" tstamps="/"/></design>
<components>
 <comp ref="O1"><value>IdealOpAmp</value><libsource lib="Fixture" part="IdealOpAmp"/></comp>
 <comp ref="R1"><value>1k</value><libsource lib="Device" part="R"/></comp>
 <comp ref="R2"><value>100k</value><libsource lib="Device" part="R"/></comp>
</components>
<libparts>
 <libpart lib="Fixture" part="IdealOpAmp"><pins>
  <pin num="1" type="output"/><pin num="2" type="input" name="-"/><pin num="3" type="input" name="+"/>
 </pins></libpart>
 <libpart lib="Device" part="R"><pins><pin num="1" type="passive"/><pin num="2" type="passive"/></pins></libpart>
</libparts>
<nets>
 <net code="1" name="/IN"><node ref="O1" pin="3" pintype="input" pinfunction="+"/></net>
 <net code="2" name="/BUFFER">
  <node ref="O1" pin="1" pintype="output"/><node ref="O1" pin="2" pintype="input" pinfunction="-"/>
  <node ref="R1" pin="1" pintype="passive"/>
 </net>
 <net code="3" name="/OUT"><node ref="R1" pin="2" pintype="passive"/><node ref="R2" pin="1" pintype="passive"/></net>
 <net code="4" name="/GND"><node ref="R2" pin="2" pintype="passive"/></net>
</nets></export>"""

# Written independently of native XML conversion and generator. The ideal
# output buffer isolates the model's dominant pole from the 1k/100k load.
REFERENCE = """.netlist
Eol raw 0 in internal 100000
Rp raw pole 1000
Cp pole 0 0.000015915494309189535
Ed internal 0 pole 0 1
Rseries internal out 1000
Rload out 0 100000
.end
"""


class NativeLoadedFollowerTests(unittest.TestCase):
    def test_buffered_output_sees_the_explicit_load(self):
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "loaded-follower.xml"
            source.write_text(XML)
            out = root / "converted"
            result = convert(source, out, opamp=DominantPole(100000, 1000000))
            self.assertEqual(result["status"], "passed", result)
            self.assertEqual(result["input_kind"], "kicad_xml")
            self.assertEqual(result["hardware"], "not_run")
            output, _ = impulse((out / "Circuit.vult").read_text())
            fs = 48000
            audio_hz = np.geomspace(20, 20000, 64)
            warped = fs / np.pi * np.tan(np.pi * audio_hz / fs)
            measured = np.exp(-2j * np.pi * audio_hz[:, None] * np.arange(len(output)) / fs) @ output
            # Moving feedback to the jack makes its gain ~unity and must fail.
            wrong = REFERENCE.replace("in internal 100000", "in out 100000")
            oracle = ac_responses({"loaded": REFERENCE, "wrong": wrong}, warped)
            nominal = errors(measured, np.asarray(oracle["loaded"]))
            mutant = errors(measured, np.asarray(oracle["wrong"]))
            print("loaded follower", nominal, "jack-sense mutant", mutant)
            self.assertLess(nominal["max_gain_db"], 1e-4, nominal)
            self.assertLess(nominal["max_phase_deg"], 1e-3, nominal)
            self.assertGreater(mutant["max_gain_db"], 0.08, mutant)

    def test_passive_port_marker_is_not_a_switched_or_active_jack_model(self):
        added = XML.replace("</components>", """
<comp ref="J1"><value>OUT</value><libsource lib="Connector" part="Conn_01x01_Pin"/>
<fields><field name="C2D.PassiveBoundary">OUT</field></fields></comp></components>""")
        added = added.replace("</libparts>", """
<libpart lib="Connector" part="Conn_01x01_Pin"><pins><pin num="1" type="passive" name="Pin_1"/></pins></libpart></libparts>""")
        added = added.replace('<node ref="R2" pin="1" pintype="passive"/>', '<node ref="R2" pin="1" pintype="passive"/><node ref="J1" pin="1" pintype="passive" pinfunction="Pin_1"/>')
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            path = root / "marker.xml"
            path.write_text(added)
            with self.assertRaisesRegex(ValueError, "Passive boundaries support only stock literal"):
                convert(path, root / "rejected", opamp=DominantPole(100000, 1000000))
            self.assertFalse((root / "rejected").exists())
