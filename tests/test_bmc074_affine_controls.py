"""Ideal fixed-control BMC074 source diagnostic, not a physical or live-control model."""
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
import numpy as np

from circuit2dsp.circuit_catalog import load_record
from circuit2vult.automatic import convert
from scripts.report_rc_fidelity import render_filter
from scripts.spice_decks import diode_probes

POSITIONS = (0., .25, .5, .75, 1.)
STIMULUS = np.array([0., .1, -.2, .4, -.3, 0., -.1, .25])


def split(lines, name, hi, wiper, lo, position):
    # Actual linear potentiometer arms; exact ideal endpoint shorts.
    for i, (a, b, resistance) in enumerate(((hi, wiper, 100000*(1-position)),
                                           (wiper, lo, 100000*position))):
        if resistance:
            lines.append(f"R{name}{i} {a} {b} {resistance:g}")
        else:
            lines.append(f"V{name}{i} {a} {b} 0")


def reference(p, q, input_resistance=47000, reversed_offset=False):
    lines = [".netlist", "Vplus railp 0 12", "Vminus railm 0 -12",
             "Rrailp railp top 47000", "Rrailm railm bottom 47000"]
    split(lines, "att", "in", "att", "0", p)
    split(lines, "offset", "top", "offset", "bottom", 1-q if reversed_offset else q)
    lines.extend((f"Rinput att sum {input_resistance}", "Roffset offset sum 100000",
                  "Rfeedback first sum 100000", "Efirst first 0 0 sum 1e9",
                  "Rsecond first sum2 100000", "Rfeedback2 second sum2 100000",
                  "Esecond second 0 0 sum2 1e9", "Riso1 first oneg 1000",
                  "Riso2 second opos 1000", "Rload1 oneg 0 100000", "Rload2 opos 0 100000",
                  ".end"))
    return "\n".join(lines)


def coefficients(p, q):
    # Independent Thevenin reduction of both loaded pots, including rail-feed
    # resistors. No ideal unloaded-pot shortcut for intermediate positions.
    lower = 47000 + 100000*q
    upper = 47000 + 100000*(1-q)
    vth = 12*(lower-upper)/(lower+upper)
    rth = lower*upper/(lower+upper)
    gain = -100000*p/(47000+100000*p*(1-p))*100/101
    offset = -100000*vth/(100000+rth)*100/101
    return gain, offset


def compile_affine(gain, offset, values):
    source = f"""fun filter_sample(x:real, setting:real):real {{
  return ({gain:.17e}) * x + ({offset:.17e});
}}
fun process(x:real):real {{ return filter_sample(x, 1.0); }}
fun noteOn(note:int, velocity:int, channel:int) {{}}
fun noteOff(note:int, channel:int) {{}}
fun controlChange(control:int, value:int, channel:int) {{}}
"""
    return render_filter(source, values)[0]


class AffineControlTest(TestCase):
    def test_all_loaded_pot_positions_dc_and_compiled_pwl(self):
        for p, q in product(POSITIONS, repeat=2):
            with self.subTest(attenuation=p, offset=q):
                drive, dc, audio = diode_probes(reference(p, q), STIMULUS, 48000,
                                                  ("oneg", "opos"))
                gain, offset = coefficients(p, q)
                for node, polarity in (("oneg", 1), ("opos", -1)):
                    expected = polarity*(gain*drive+offset)
                    actual = compile_affine(polarity*gain, polarity*offset,
                                            np.concatenate((drive, STIMULUS)))
                    self.assertLess(np.max(np.abs(dc[node]-expected)), 1e-7)
                    self.assertLess(np.max(np.abs(actual[:201]-dc[node])), 1e-7)
                    self.assertLess(np.max(np.abs(actual[201:]-audio[node])), 1e-7)
                    self.assertLess(np.max(np.abs(actual)), 12.)
        self.assertEqual(coefficients(0, .5), (0., 0.))
        self.assertEqual(coefficients(1, .5)[1], 0.)

    def test_source_mutations_disagree_and_center_matches_catalog(self):
        p, q = .5, .75
        drive, dc, _ = diode_probes(reference(p, q), STIMULUS, 48000, ("oneg", "opos"))
        for wrong in (reference(p, q, input_resistance=100000),
                      reference(p, q, reversed_offset=True)):
            _, bad, _ = diode_probes(wrong, STIMULUS, 48000, ("oneg", "opos"))
            self.assertGreater(np.max(np.abs(bad["oneg"]-dc["oneg"])), .1)
        gain, offset = coefficients(1, .5)
        self.assertEqual(offset, 0.)
        with TemporaryDirectory() as tmp:
            for name, polarity in (("bmc074-negative", 1), ("bmc074-positive", -1)):
                path = Path(tmp) / (name+".cir")
                path.write_text(load_record(name)["studio"]["netlist"]+"\n")
                out = Path(tmp)/name
                self.assertEqual(convert(path, out)["status"], "passed")
                actual, _ = render_filter((out/"Circuit.vult").read_text(), STIMULUS)
                self.assertLess(np.max(np.abs(actual-polarity*gain*STIMULUS)), 1e-8)
