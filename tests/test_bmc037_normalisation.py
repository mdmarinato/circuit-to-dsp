"""Qualified ideal signal routing, independently checked against jack-contact SPICE."""
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
import numpy as np

from circuit2dsp.circuit_catalog import load_record
from circuit2vult.automatic import convert
from scripts.report_rc_fidelity import render_filter
from scripts.spice_decks import ac_responses

LOADS = (10_000, 100_000, 1_000_000)
MASKS = tuple(product((False, True), repeat=4))
PROBES = tuple(f"out{channel}{branch}" for channel in range(4) for branch in range(3))


def routes(mask):
    """An open jack inherits the last plugged jack; a leading open jack is undefined."""
    selected = None
    channels = []
    for channel, plugged in enumerate(mask):
        if plugged:
            selected = channel
        channels.append(selected)
    return tuple(channels)


def reference_deck(mask, driven):
    # The source oracle explicitly wires the closed normal contacts as
    # independent zero-volt shorts; it never calls routes().
    if not mask[0] or not mask[driven]:
        raise ValueError("Full-circuit reference requires a rooted input and an active drive.")
    lines = [".netlist"]
    for c, plugged in enumerate(mask):
        upstream = ("in" if c == driven else "0") if plugged else f"jack{c-1}"
        lines.extend((f"Vcontact{c} jack{c} {upstream} 0",
                      f"O{c} amp{c} amp{c} jack{c}"))
        for b, load in enumerate(LOADS):
            # 3 separate physical isolation resistors and independent output
            # loads, retaining real branch identity even with ideal amplifiers.
            pin = f"out{c}{b}"
            lines.extend((f"Riso{c}{b} amp{c} {pin} 1000", f"Rload{c}{b} {pin} 0 {load}"))
    return "\n".join(lines + [".end"])


class EurobufferNormalisationTest(TestCase):
    def test_every_jack_mask_and_rooted_fanout(self):
        self.assertEqual(len(MASKS), 16)
        references, mappings = {}, {}
        for mask in MASKS:
            selected = routes(mask)
            if not mask[0]:
                # Do NOT silently treat a floating leftmost jack as zero volts.
                self.assertIsNone(selected[0])
                for i, root in enumerate(selected):
                    left = [j for j in range(i+1) if mask[j]]
                    self.assertEqual(root, max(left) if left else None)
                with self.assertRaisesRegex(ValueError, "rooted"):
                    reference_deck(mask, next((i for i, x in enumerate(mask) if x), 0))
                continue
            for driver, plugged in enumerate(mask):
                if plugged:
                    key = "".join("1" if p else "0" for p in mask) + f"-{driver}"
                    references[key] = reference_deck(mask, driver)
                    mappings[key] = (selected, driver)
        self.assertEqual(len(references), 20)  # 8 fully rooted masks, all active drive bases
        oracle = ac_responses(references, [20, 1000, 20000], probes=PROBES)
        # One compiled single-output model for each distinct load, based on the
        # actual catalog stage. This is not a shipping twelve-output kernel.
        signals = np.array([[0, .1, -.2, .3], [0, -.3, .2, .1],
                            [0, .4, .25, -.1], [0, -.2, -.35, -.4]])
        source = load_record("bmc037-follower")["studio"]["netlist"]
        captures = {}
        with TemporaryDirectory() as tmp:
            for load in LOADS:
                self.assertEqual(source.count("RLOAD out 0 100k"), 1)
                path = Path(tmp) / f"load{load}.cir"
                path.write_text(source.replace("RLOAD out 0 100k", f"RLOAD out 0 {load}")+"\n")
                out = Path(tmp) / f"vult{load}"
                report = convert(path, out)
                self.assertEqual(report["status"], "passed")
                stage = (out / "Circuit.vult").read_text()
                samples = np.concatenate((signals.ravel(), np.zeros(4)))
                values, _ = render_filter(stage, samples)
                captures[load] = values.reshape((5, 4))
            for key, (selected, driver) in mappings.items():
                with self.subTest(key=key):
                    rows = np.asarray(oracle[key])
                    self.assertEqual(rows.shape, (3, 12))
                    expected = np.asarray([load/(load+1000) if c == driver else 0
                                           for c in selected for load in LOADS])
                    self.assertLess(np.max(np.abs(rows - expected)), 1e-7)
                    # Actual compiled stage response on each route; serial basis
                    # excitation is combined across independent inputs below.
                    for c, routed in enumerate(selected):
                        for b, load in enumerate(LOADS):
                            y = captures[load][driver if routed == driver else 4]
                            self.assertLess(np.max(np.abs(y - rows[1, c*3+b].real*signals[driver])), 1e-7)
            # Wrong jack wiring: on 1111, inlet 1 must not drive channel 2.
            row = np.asarray(oracle["1111-0"])[1]
            wrong = captures[100_000][0]
            self.assertGreater(np.max(np.abs(wrong - row[4].real*signals[0])), .05)
            # All plugged input waveforms can be active simultaneously. Because
            # this is an ideal linear routing model, sum the independently
            # measured basis oracle and compare with actual compiled values.
            for mask in MASKS:
                if not mask[0]:
                    continue
                selected = routes(mask)
                prefix = "".join("1" if p else "0" for p in mask)
                for c, routed in enumerate(selected):
                    for b, load in enumerate(LOADS):
                        target = np.zeros(4)
                        for driver, plugged in enumerate(mask):
                            if plugged:
                                target += np.asarray(oracle[f"{prefix}-{driver}"])[1, c*3+b].real*signals[driver]
                        self.assertLess(np.max(np.abs(captures[load][routed]-target)), 1e-7)
