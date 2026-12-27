"""Numerical one-trigger boundary; not a device model or an audio renderer."""
import ctypes as c
import json
import math

import numpy as np

from circuit2dsp.spice_runtime import load_spice
from scripts.check_factory_compressor import Vec

R = 500_000
C = 1e-7
WIDTH = R * C * math.log(3)
SETUP = 10e-6
END = 0.1
CASES = {
    "short": 0.001,
    "released_20us_early": WIDTH - 20e-6,
    "released_5us_early": WIDTH - 5e-6,
    "held_80ms": 0.08,
}


def expected(release_s):
    """Only label the released-early domain, not a guaranteed chip response."""
    return {
        "fixed_edge_s": WIDTH,
        "level_qualified_edge_s": max(WIDTH, release_s),
        "meets_10us_release_margin": release_s <= WIDTH - SETUP,
    }


def falling_edge(time, trace):
    if (time.ndim != 1 or len(time) < 2 or time.shape != trace.shape or not np.isfinite(time).all()
            or not np.isfinite(trace).all() or np.any(np.diff(time) <= 0)):
        raise ValueError("Invalid simulator trace.")
    high = trace > 0.5
    falls, = np.where(high[:-1] & ~high[1:])
    if len(falls) != 1 or not high[0] or high[-1] or np.any(~high[:-1] & high[1:]):
        raise ValueError("Expected a single falling transition from an initially high output.")
    i = falls[0]
    return float((time[i] + time[i + 1]) * 0.5)


def trial(lib, step):
    # An initially discharged timing node begins its charge at t=0. There
    # is one already-accepted trigger, no feedback/discharge, reset, second
    # trigger, or physical timer. Only the end predicates are compared.
    deck = ["One accepted trigger, isolated RC and two end predicates",
            "Vrail vcc 0 9", f"Rcharge vcc cap {R}", f"Ctiming cap 0 {C} ic=0",
            "Bfixed fixed 0 V=ternary_fcn(v(cap)<6,1,0)",
            ".options reltol=1e-8 abstol=1e-12 vntol=1e-10"]
    for i, release in enumerate(CASES.values()):
        deck += [
            f"Vtr{i} tr{i} 0 PWL(0 0 {release-1e-9:.16g} 0 {release+2e-9:.16g} 9 {END} 9)",
            f"Bend{i} end{i} 0 V=ternary_fcn((v(cap)<6)||(v(tr{i})<3),1,0)",
        ]
    deck += [f".tran {step:.16g} {END} 0 {step:.16g} uic", ".end"]
    lines = (c.c_char_p * (len(deck) + 1))(*(line.encode() for line in deck), None)
    assert lib.ngSpice_Circ(lines) == 0
    assert lib.ngSpice_Command(b"run") == 0

    def trace(name):
        raw = lib.ngGet_Vec_Info(name.encode())
        if not raw or not raw.contents.real or raw.contents.length < 2:
            raise ValueError(f"Missing simulator trace: {name}")
        return np.ctypeslib.as_array(raw.contents.real, shape=(raw.contents.length,))

    try:
        time = trace("time")
        if time[-1] < END * .999999:
            raise ValueError("Transient ended before the observation window.")
        fixed = falling_edge(time, trace("v(fixed)"))
        return {name: {"fixed_edge_s": fixed,
                       "level_qualified_edge_s": falling_edge(time, trace(f"v(end{i})"))}
                for i, name in enumerate(CASES)}
    finally:
        lib.ngSpice_Command(b"destroy all")


def main():
    lib = load_spice()
    assert lib.ngSpice_Init(*([None] * 7)) == 0
    lib.ngSpice_Circ.argtypes = [c.POINTER(c.c_char_p)]
    lib.ngSpice_Command.argtypes = [c.c_char_p]
    lib.ngGet_Vec_Info.argtypes = [c.c_char_p]
    lib.ngGet_Vec_Info.restype = c.POINTER(Vec)
    for step in (4e-6, 2e-6):
        observed = trial(lib, step)
        for name, release in CASES.items():
            truth = expected(release)
            assert all(abs(value - truth[key]) <= step for key, value in observed[name].items())
        # The shortcut appears correct on short triggers but fails long ones.
        assert abs(observed["held_80ms"]["fixed_edge_s"] -
                   observed["held_80ms"]["level_qualified_edge_s"]) > .02
        print(json.dumps({"scope": "ideal_one_trigger_boundary_only", "max_step_s": step,
                          "cases": {n: {"release_s": release, "ideal": expected(release),
                                        "ngspice": observed[n]} for n, release in CASES.items()}}))


if __name__ == "__main__":
    main()
