"""Numeric proof of an authored ideal contact, not hardware or an importer."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import sys
import unittest

import numpy as np

DECK = """Owned finite-resistance jack transient
Vbuffer buffer 0 DC 1
Rseries buffer common 1000
Vcontrol control 0 PWL(0 0 1m 0 1.1m 1 5m 1 5.1m 0 9m 0)
S1 common tip {pins} contact OFF
.model contact SW(RON=1m ROFF=1e12 VT=0.5 VH=0.1)
Rload tip 0 {load}
Cload tip 0 100n
.end
"""
COMMANDS = """
from circuit2dsp.spice_runtime import load_spice
from sys import argv
lib = load_spice()
lib.ngSpice_Init(*([None] * 7))
for command in ('source ' + argv[1], 'tran 1u 9m 0 1u',
                'wrdata ' + argv[2] + ' v(control) v(common) v(tip)'):
    if lib.ngSpice_Command(command.encode()):
        raise SystemExit(command)
"""


def trace(pins="control 0", load=100000):
    with TemporaryDirectory(prefix="owned-jack-") as temporary:
        root = Path(temporary)
        source, result = root / "jack.cir", root / "trace.tsv"
        source.write_text(DECK.format(pins=pins, load=load))
        subprocess.run([sys.executable, "-c", COMMANDS, str(source), str(result)],
                       check=True, timeout=15)
        values = np.loadtxt(result)
    assert values.shape[1] == 6 and np.all(np.diff(values[:, 0]) > 0)
    np.testing.assert_array_equal(values[:, 0], values[:, 2])
    np.testing.assert_array_equal(values[:, 0], values[:, 4])
    return values[:, (0, 1, 3, 5)]


def analytical(times, load=100000):
    # Piecewise Thevenin solution for the capacitor at the tip. The supply
    # branch is a 1 V stiff source through 1k + independently selected
    # contact resistance. The load is always installed, never inferred.
    inserted, removed = 0.00106, 0.00506
    closed, opened = 1000.001, 1000 + 1e12

    def limits(series):
        return load / (load + series), 100e-9 / (1 / series + 1 / load)

    off, tau_off = limits(opened)
    on, tau_on = limits(closed)
    at_removal = on + (off - on) * np.exp(-(removed - inserted) / tau_on)
    return np.where(times < inserted, off, np.where(times < removed,
        on + (off - on) * np.exp(-(times - inserted) / tau_on),
        off + (at_removal - off) * np.exp(-(times - removed) / tau_off)))


class AuthoredJackTransientTests(unittest.TestCase):
    def test_control_thresholds_and_electrical_response(self):
        data = trace()
        time, control, common, tip = data.T
        # The unloaded common is near 1 V; insertion drops it immediately
        # while tip charges. At removal it jumps back near 1 V while tip
        # remains continuous. Infer neither edge from the PWL control alone.
        inserted = time[np.flatnonzero(common < 0.5)[0]]
        removed = time[np.flatnonzero((time > 0.005) & (common > 0.999))[0]]
        self.assertAlmostEqual(inserted, 0.00106, delta=2e-6)
        self.assertAlmostEqual(removed, 0.00506, delta=2e-6)
        self.assertAlmostEqual(np.interp(inserted, time, control), 0.6, delta=0.02)
        self.assertAlmostEqual(np.interp(removed, time, control), 0.4, delta=0.02)
        probes = np.array([0.0005, 0.00109, 0.00120, 0.002, 0.005,
                           0.00508, 0.006, 0.008])
        np.testing.assert_allclose(np.interp(probes, time, tip), analytical(probes),
                                   atol=0.006, rtol=0)
        self.assertLess(np.interp(0.00109, time, tip), 0.30)
        self.assertGreater(np.interp(0.00508, time, tip), 0.98)
        self.assertLess(np.interp(0.008, time, tip), 0.75)

    def test_wrong_polarity_and_wrong_load_change_the_electrical_result(self):
        for pins, load, time, minimum_error in (
            ("0 control", 100000, 0.002, 0.98),
            ("control 0", 10000, 0.008, 0.60),
        ):
            data = trace(pins, load)
            actual = np.interp(time, data[:, 0], data[:, 3])
            self.assertGreater(abs(actual - analytical(np.array([time]))[0]), minimum_error)
