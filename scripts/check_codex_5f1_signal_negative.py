"""Demonstrate why AC convergence of the pinned 5F1 DC deck is not signal qualification."""
import argparse
import ctypes as c
import json
import math
from pathlib import Path

from check_codex_5f1_dc import REVISION, SHA256, Vec, checked_deck, load_inputs, load_spice


class Complex(c.Structure):
    _fields_ = [("real", c.c_double), ("imag", c.c_double)]


def run(source):
    checked = checked_deck(load_inputs(source))
    supply = "VBP1 BP1 0 DC 340"
    if checked[-2:] != [".op", ".end"] or checked.count(supply) != 1:
        raise ValueError("Unexpected pinned deck.")
    blank = checked[:-2] + [".ac dec 3 20 20000", ".end"]
    rail = [line + " AC 1" if line == supply else line for line in blank]
    lib = load_spice()
    callback = c.CFUNCTYPE(c.c_int, c.c_char_p, c.c_int, c.c_void_p)
    output = []

    @callback
    def collect(line, _ident, _user):
        output.append(line.decode(errors="replace"))
        return 0

    lib.ngSpice_Init.argtypes = [callback, *([c.c_void_p]*6)]
    lib.ngSpice_Circ.argtypes = [c.POINTER(c.c_char_p)]
    lib.ngSpice_Command.argtypes = [c.c_char_p]
    lib.ngGet_Vec_Info.argtypes = [c.c_char_p]
    lib.ngGet_Vec_Info.restype = c.POINTER(Vec)
    if lib.ngSpice_Init(collect, None, None, None, None, None, None) != 0:
        raise RuntimeError("Could not initialize ngspice.")
    lib.ngSpice_Command(b"version")
    simulator = next((line.split("**", 1)[1].strip() for line in output if "** ngspice-" in line),
                     "ngspice shared library")

    def vector(name):
        pointer = lib.ngGet_Vec_Info(name.encode("ascii"))
        if not pointer:
            return None
        value = pointer.contents
        if value.imag:
            z = c.cast(value.imag, c.POINTER(Complex))
            return [complex(z[i].real, z[i].imag) for i in range(value.length)]
        if not value.real:
            raise RuntimeError(f"Missing numeric data for {name}.")
        return [complex(value.real[i]) for i in range(value.length)]

    def evaluate(deck):
        data = (c.c_char_p * (len(deck)+1))(*(line.encode("ascii") for line in deck), None)
        if lib.ngSpice_Circ(data) != 0 or lib.ngSpice_Command(b"run") != 0:
            raise RuntimeError("The negative control must converge.")
        try:
            hz = vector("frequency")
            if hz is None or len(hz) != 10 or not (math.isclose(hz[0].real, 20) and math.isclose(hz[-1].real, 20000)):
                raise RuntimeError("Expected the complete AC sweep.")
            maxima = {}
            for node in ("bp1", "p1a", "p1b", "g2"):
                values = vector(f"v({node})")
                if not values or len(values) != len(hz) or not all(math.isfinite(abs(z)) for z in values):
                    raise RuntimeError(f"Missing finite internal response at {node}.")
                maxima[node] = max(abs(z) for z in values)
            if vector("v(out)") is not None or vector("v(speaker)") is not None:
                raise RuntimeError("The negative control unexpectedly has a load-output vector.")
            return {"point_count": len(hz), "max_internal_ac_v_per_v": maxima, "signal_output_available": False}
        finally:
            if lib.ngSpice_Command(b"destroy all") != 0:
                raise RuntimeError("Could not clear the AC plot.")

    no_drive, supply_only = evaluate(blank), evaluate(rail)
    values = supply_only["max_internal_ac_v_per_v"]
    if (max(no_drive["max_internal_ac_v_per_v"].values()) > 1e-12
            or not math.isclose(values["bp1"], 1, rel_tol=0, abs_tol=1e-12)
            or min(values.values()) <= .01):
        raise RuntimeError("The non-signal negative controls did not behave as predicted.")
    return {"status": "negative_control_passed", "signal_qualification": "blocked",
            "scope": "AC analyses of the pinned DC deck only, not a factory or physical signal model",
            "revision": REVISION, "input_sha256": SHA256, "simulator": simulator,
            "ac_command_only": no_drive, "ideal_supply_stimulus_only": supply_only,
            "reason": "No declared signal path through a volume wiper and loaded transformer secondary."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Local checkout of the pinned Circuit Codex revision")
    print(json.dumps(run(parser.parse_args().source), indent=2))
