"""Compare the pinned CircuitJS relaxation topology to an ideal bipolar RC oracle."""
import argparse
import ctypes as c
from dataclasses import dataclass
from hashlib import sha256
import json
import math
from pathlib import Path

import numpy as np

from circuit2dsp.spice_runtime import load_spice
from scripts.check_factory_compressor import Vec
from scripts.check_factory_timer_pair import crossing

SOURCE_SHA256 = "65227fec8af312c46f41e5838d7cbba6091e577e259393628a3994eccc6a400d"
SAVED_TIMING = -1.5681323209337186
DURATION = .040


@dataclass(frozen=True)
class BipolarReference:
    high: float
    low: float
    timing_ohms: float
    capacitance_f: float
    feedback_ohms: float
    ground_ohms: float

    def __post_init__(self):
        values = (self.high, self.low, self.timing_ohms, self.capacitance_f,
                  self.feedback_ohms, self.ground_ohms)
        if (not all(map(math.isfinite, values)) or not self.low < 0 < self.high
                or min(values[2:]) <= 0):
            raise ValueError("Expected finite bipolar rails and positive passive values.")
        tau = self.timing_ohms * self.capacitance_f
        minus, plus = self.thresholds
        if (not math.isfinite(tau) or tau <= 0
                or not self.low < minus < 0 < plus < self.high):
            raise ValueError("Time constant or divider is outside the numerical range.")

    @property
    def thresholds(self):
        beta = self.ground_ohms / (self.feedback_ohms + self.ground_ohms)
        return self.low * beta, self.high * beta

    def first_rise(self, initial):
        lower, _ = self.thresholds
        if not math.isfinite(initial) or not lower < initial <= self.high:
            raise ValueError("Saved timing voltage is inconsistent with low-state startup.")
        return self.timing_ohms * self.capacitance_f * math.log1p(
            (initial - lower) / (lower - self.low))

    @property
    def period(self):
        lower, upper = self.thresholds
        return self.timing_ohms * self.capacitance_f * (
            math.log1p((upper - lower) / (self.high - upper))
            + math.log1p((upper - lower) / (lower - self.low)))


ORIGINAL = BipolarReference(15., -15., 10_000., 400e-9, 100_000., 100_000.)
ASYMMETRIC = BipolarReference(12., -8., 12_000., 500e-9, 30_000., 10_000.)


def simulate(initial, max_step, high=ORIGINAL.high, low=ORIGINAL.low, *,
             timing_ohms=ORIGINAL.timing_ohms, capacitance_f=ORIGINAL.capacitance_f,
             feedback_ohms=ORIGINAL.feedback_ohms, ground_ohms=ORIGINAL.ground_ohms):
    # Independently authored ideal Schmitt state element, not the CircuitJS op-amp solver.
    # The saved plus and minus voltages in the pinned example select the low state.
    divider = ground_ohms / (ground_ohms + feedback_ohms)
    hi_threshold, lo_threshold = divider * high, divider * low
    vt, vh = (hi_threshold + lo_threshold) / 2, (hi_threshold - lo_threshold) / 2
    rows = [
        "Independent bipolar relaxation reference", "Vlogic rail 0 1",
        "Slogic rail state timing 0 switch ON", "Rlogic state 0 100k",
        f".model switch SW(RON=1m ROFF=1e12 VT={vt:.12g} VH={vh:.12g})",
        f"Boutput out 0 V={high:.12g}+({low-high:.12g})*V(state)",
        f"Rtiming out timing {timing_ohms:.17g}",
        f"Ctiming timing 0 {capacitance_f:.17g} ic={initial:.17g}",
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
    for name, ref, initial in (
        ("saved", ORIGINAL, SAVED_TIMING), ("zero_capacitor_low_state", ORIGINAL, 0.),
        ("authored_asymmetric", ASYMMETRIC, -1.),
    ):
        first, period = ref.first_rise(initial), ref.period
        coarse, fine = (simulate(initial, step, **vars(ref)) for step in limits)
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
    swapped = simulate(-1., limits[-1], **{
        **vars(ASYMMETRIC), "feedback_ohms": ASYMMETRIC.ground_ohms,
        "ground_ohms": ASYMMETRIC.feedback_ohms,
    })
    assert len(swapped) >= 2
    swapped_period_delta = float(abs(np.mean(np.diff(swapped)) - ASYMMETRIC.period))
    assert swapped_period_delta > .010
    print(json.dumps({
        "scope": "separate ideal RC and hysteresis oracle, not an exact simulator or export",
        "source_sha256": observed_sha, "max_steps_s": limits, "cases": cases,
        "unbiased_0_to_5v_control_edges": rail_control,
        "asymmetric_swapped_divider_period_error_s": swapped_period_delta,
    }, indent=2))


if __name__ == "__main__":
    main()
