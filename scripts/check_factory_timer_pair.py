"""Compare timer RC timing to an independent, fixed ngspice reference deck.

The astable uses a real simulated RC network and a hysteretic switch. Two
separate RC transients measure one-shot widths; applying those measured
widths to the measured clock edges verifies event classification. This is
not a vendor model or a single SPICE circuit with a complete 556 latch.
"""
import ctypes as c
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.check_factory_compressor import Vec
from circuit2dsp.spice_runtime import load_spice
from circuit2vult.timer_pair import compile_timer_pair
from circuit2vult.timer_pair_audio import render_c, wave_table

CANONICAL = (ROOT / "fixtures/factory/two-timer-oscillator.cir").read_bytes()
# Independent RC deck, normalized to 1 V. No uploaded line is passed to ngspice.
ORACLE = [
    "Independent RC and hysteresis reference",
    "V0 rail 0 1",
    "R1 rail d 10k",
    "R2 d ramp 22k",
    "C0 ramp 0 100n ic=0",
    "S0 d 0 ramp 0 sch OFF",
    ".model sch SW(RON=1m ROFF=1e12 VT=.5 VH=.16666666666666667)",
    "R3 rail slow 50k", "C3 slow 0 100n ic=0",
    "R4 rail fast 20k", "C4 fast 0 100n ic=0",
    ".options reltol=1e-8 abstol=1e-12 vntol=1e-10",
]


def crossing(t, y, level, rising):
    before, after = y[:-1], y[1:]
    direction = ((before < level) & (after >= level) if rising
                 else (before >= level) & (after < level))
    i = np.flatnonzero(direction)
    weight = (level - y[i]) / (y[i + 1] - y[i])
    return t[i] + weight * (t[i + 1] - t[i])


def spice(step):
    lib = load_spice()
    assert lib.ngSpice_Init(*([None] * 7)) == 0
    lib.ngGet_Vec_Info.argtypes = [c.c_char_p]
    lib.ngGet_Vec_Info.restype = c.POINTER(Vec)
    rows = ORACLE + [f".tran {step:g} 0.03 0 {step:g} uic", ".end"]
    deck = (c.c_char_p * (len(rows) + 1))(*(s.encode() for s in rows), None)
    assert lib.ngSpice_Circ(deck) == 0
    assert lib.ngSpice_Command(b"run") == 0

    def trace(name):
        ptr = lib.ngGet_Vec_Info(name.encode())
        assert ptr and ptr.contents.length > 0
        vec = ptr.contents
        return np.ctypeslib.as_array(vec.real, shape=(vec.length,)).copy()

    t = trace("time")
    assert t[-1] >= .0299999
    edge = crossing(t, trace("d"), .5, False)
    widths = [crossing(t, trace(node), 2 / 3, True)[0] for node in ("slow", "fast")]
    assert lib.ngSpice_Command(b"destroy all") == 0
    return edge, widths


def classify(edges, width):
    stop, chosen = -1, []
    for edge in edges:
        if edge >= stop:
            chosen.append(edge)
            stop = edge + width
    return np.array(chosen)


def native_library(model, folder):
    source = folder / "timer.c"
    binary = folder / "timer.so"
    source.write_text(render_c(model, wave_table(model)))
    subprocess.run(["cc", "-std=c99", "-O2", "-Wall", "-Wextra", "-Werror",
                    "-pedantic", "-shared", "-fPIC", str(source), "-lm", "-o", str(binary)],
                   check=True)
    native = c.CDLL(str(binary))
    native.timer_pair_gate.argtypes, native.timer_pair_gate.restype = [c.c_double], c.c_int
    return native.timer_pair_gate, hashlib.sha256(source.read_bytes()).hexdigest()


def main():
    edges, widths = spice(2.5e-7)
    fine_edges, fine_widths = spice(1.25e-7)
    assert len(edges) == len(fine_edges) and len(edges) >= 7
    assert max(abs(edges - fine_edges)) < 2e-6
    assert max(abs(np.array(widths) - fine_widths)) < 1e-7
    cases = []
    for name, source, width, divided in [
        ("nominal", CANONICAL, fine_widths[0], 2),
        ("fast_pulse", CANONICAL.replace(b"50k", b"20k"), fine_widths[1], 1),
    ]:
        ideal = compile_timer_pair(source)
        observed = classify(fine_edges, width)
        reference = ideal.first_fall + np.arange(len(observed)) * ideal.period
        assert len(observed) == len(fine_edges[::divided])
        discrepancy = float(max(abs(reference - observed)))
        assert discrepancy < 2e-6 and abs(ideal.pulse_width - width) < 1e-7
        with TemporaryDirectory() as temp:
            gate, c_hash = native_library(ideal, Path(temp))
            # Compare digital state away from the measured analog crossing's
            # uncertainty: check both ends, every ignored edge, and all samples
            # except a 3 us band around a rising/falling event.
            boundaries = np.r_[observed, observed + width]
            time = np.arange(round(.03 * 96000)) / 96000
            sample = time[np.min(abs(time[:, None] - boundaries), axis=1) > 3e-6]
            expected = np.any((sample[:, None] >= observed) &
                              (sample[:, None] < observed + width), axis=1)
            actual = np.fromiter((gate(t) for t in sample), int)
            assert np.array_equal(actual, expected)
        cases.append({
            "case": name, "clock_edges": len(fine_edges), "accepted_edges": len(observed),
            "clock_hz": 1 / float(np.mean(np.diff(fine_edges))),
            "measured_width_s": width, "ideal_frequency_hz": 1 / ideal.period,
            "max_edge_disagreement_s": discrepancy, "gate_samples_checked": len(sample),
            "gate_mismatches": int(np.sum(actual != expected)),
            "c_sha256": c_hash,
        })
    print(json.dumps({"scope": "isolated_analog_rc_and_measured_edge_classification",
                      "physical_556": False, "cases": cases}, indent=2))


if __name__ == "__main__":
    main()
