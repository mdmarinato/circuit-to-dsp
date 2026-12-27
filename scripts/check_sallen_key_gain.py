"""Compare an authored gain stage to an independent literal SPICE deck."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from circuit2dsp.converter import analyze_netlist
from scripts.report_rc_fidelity import errors, impulse
from scripts.spice_decks import ac_responses

ORACLE = """.netlist
RA in a 10000
RB a b 10000
CX a out 10n
CY b 0 10n
RGA inv 0 10000
RFA out inv 6000
EAMP out 0 b inv 1e9
.end
"""


def main():
    source = (ROOT / "fixtures/factory/sallen-key-gain.cir").read_bytes()
    hz = np.geomspace(20, 20000, 64)
    analog_hz = 48000 / np.pi * np.tan(np.pi * hz / 48000)
    spice = np.asarray(ac_responses({"independent": ORACLE}, analog_hz)["independent"])
    s = 2j * np.pi * analog_hz
    analytic = 1.6 / (1 + 0.00014*s + 1e-8*s*s)
    expected = errors(analytic, spice)
    assert expected["max_gain_db"] < 1e-4 and expected["max_phase_deg"] < 1e-3
    report = {}
    for label, net, gain in (
        ("nominal", source, 1.6),
        ("gain_mutant", source.replace(b"Rf out minus 6k", b"Rf out minus 4k"), 1.4),
        ("capacitor_mutant", source.replace(b"C1 a out 10n", b"C1 a out 5n"), 1.6),
    ):
        model = analyze_netlist(net)
        assert model["kind"] == "feedback_network"
        samples, kernel = impulse(model["source"])
        dc = float(samples.sum())
        assert abs(dc - gain) < 1e-6
        response = np.exp(-2j*np.pi*hz[:, None]*np.arange(len(samples))/48000) @ samples
        report[label] = {**errors(response, spice), "dc_gain": dc, "kernel_sha256": kernel,
                         "vult_sha256": sha256(model["source"].encode()).hexdigest()}
    assert report["nominal"]["max_gain_db"] < 1e-4
    assert report["nominal"]["max_phase_deg"] < 1e-3
    assert report["gain_mutant"]["max_gain_db"] > 1
    assert report["capacitor_mutant"]["max_phase_deg"] > 10
    for resistor in (b"20k", b"22k"):
        try:
            analyze_netlist(source.replace(b"Rf out minus 6k", b"Rf out minus " + resistor))
        except ValueError as error:
            assert "undamped or redundant state" in str(error)
        else:
            raise AssertionError("The undamped or unstable circuit was accepted")
    print(json.dumps({"sample_rate_hz": 48000, "ac_points": len(hz),
                      "fixture_sha256": sha256(source).hexdigest(),
                      "analytic_vs_reference": expected,
                      "compiled_vs_reference": report}, indent=2))


if __name__ == "__main__":
    main()
