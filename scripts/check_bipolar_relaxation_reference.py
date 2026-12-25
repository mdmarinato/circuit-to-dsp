"""Compare the pinned CircuitJS relaxation topology to an ideal bipolar RC oracle."""
import argparse
import ctypes as c
from hashlib import sha256
import json
import math
from pathlib import Path

import numpy as np

from circuit2dsp.spice_runtime import load_spice
from scripts.check_factory_compressor import Vec
from scripts.check_factory_timer_pair import crossing

SOURCE_SHA256 = "65227fec8af312c46f41e5838d7cbba6091e577e259393628a3994eccc6a400d"
BETA, TAU = .5, .004
HIGH, LOW = 15., -15.
SAVED_TIMING = -1.5681323209337186
DURATION = .040


def theoretical(initial):
    """Time to the first lower threshold and the later full bipolar period."""
    first = TAU * math.log((initial - LOW) / (BETA * LOW - LOW))
    period = 2 * TAU * math.log((1 + BETA) / (1 - BETA))
    return first, period


def simulate(initial, max_step, high=HIGH, low=LOW):
    # Independently authored ideal Schmitt state element, not the CircuitJS op-amp solver.
    # The saved plus and minus voltages in the pinned example select the low state.
    hi_threshold, lo_threshold = BETA * high, BETA * low
    vt, vh = (hi_threshold + lo_threshold) / 2, (hi_threshold - lo_threshold) / 2
    rows = [
        "Independent bipolar relaxation reference", "Vlogic rail 0 1",
        "Slogic rail state timing 0 switch ON", "Rlogic state 0 100k",
        f".model switch SW(RON=1m ROFF=1e12 VT={vt:.12g} VH={vh:.12g})",
        f"Boutput out 0 V={high:.12g}+({low-high:.12g})*V(state)",
        "Rtiming out timing 10k", f"Ctiming timing 0 400n ic={initial:.17g}",
        ".options reltol=1e-8 abstol=1e-12 vntol=1e-10",
        f".tran {max_step:.12g} {DURATION:.12g} 0 {max_step:.12g} uic", ".end",
    ]
    lib = load_spice()
    assert lib.ngSpice_Init(*([None] * 7)) == 0
    lib.ngGet_Vec_Info.argtypes = [c.c_char_p]
    lib.ngGet_Vec_Info.restype = c.POINTER(Vec)
    deck = (c.c_char_p * (len(rows) + 1))(*(s.encode("ascii") for s in rows), None)
    assert lib.ngSpice_Circ(deck) == 0
    assert lib.ngSpice_Command(b"run") == 0

    def vector(name):
        ptr = lib.ngGet_Vec_Info(name.encode("ascii"))
        assert ptr and ptr.contents.length > 0
        vec = ptr.contents
        return np.ctypeslib.as_array(vec.real, shape=(vec.length,)).copy()

    try:
        time, signal = vector("time"), vector("out")
        assert time[-1] >= DURATION - 1e-9
        assert np.isfinite(time).all() and np.isfinite(signal).all()
        assert np.all(np.diff(time) > 0)
        return crossing(time, signal, (high + low) / 2, True)
    finally:
        assert lib.ngSpice_Command(b"destroy all") == 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path, help="Pinned CircuitJS relaxosc.txt")
    observed_sha = sha256(parser.parse_args().original.read_bytes()).hexdigest()
    if observed_sha != SOURCE_SHA256:
        raise ValueError("Use the exact pinned CircuitJS relaxation drawing.")
    limits = (2.5e-7, 1.25e-7)
    cases = {}
    for name, initial in (("saved", SAVED_TIMING), ("zero_capacitor_low_state", 0.)):
        first, period = theoretical(initial)
        coarse, fine = (simulate(initial, step) for step in limits)
        assert len(coarse) == len(fine) and len(fine) >= 4
        refinement = float(np.max(abs(coarse - fine)))
        assert refinement < 2e-6
        first_error = float(abs(fine[0] - first))
        period_error = float(np.max(abs(np.diff(fine) - period)))
        assert first_error < 2e-6 and period_error < 2e-6
        cases[name] = {
            "first_rise_s": float(fine[0]), "predicted_first_rise_s": first,
            "period_hz": float(1 / np.mean(np.diff(fine))), "expected_hz": 1 / period,
            "first_error_s": first_error, "max_period_error_s": period_error,
            "refinement_error_s": refinement, "measured_rising_edges": len(fine),
        }
    # Changing only the rails loses the lower-threshold crossing: 0 V is now
    # both the threshold and the low-state charging asymptote, not a crossing.
    # An in-range capacitor initial voltage tests that asymptote, not clipping
    # from the original negative saved state.
    rail_control = [len(simulate(1., step, high=5., low=0.)) for step in limits]
    assert rail_control == [0, 0]
    print(json.dumps({
        "scope": "separate ideal RC and hysteresis oracle, not an exact simulator or export",
        "source_sha256": observed_sha, "max_steps_s": limits, "cases": cases,
        "unbiased_0_to_5v_control_edges": rail_control,
    }, indent=2))


if __name__ == "__main__":
    main()
