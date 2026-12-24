"""Check only the pinned Circuit Codex 5F1 DC reference; no arbitrary SPICE input."""
import argparse
import ctypes as c
import hashlib
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from circuit2dsp.spice_runtime import load_spice

REVISION = "5e969bc8434f8be733b37777bc94b46784618f52"
DECK = "amps/5f1/netlist.cir"
CHART = "amps/5f1/voltages.yaml"
MODELS = ("models/12ax7.inc", "models/6v6gt.inc")
SHA256 = {
    DECK: "aa7f34e11409c53422f91ef9ea5cab9d79caefbff54ee55c4c2dd271bdc2948f",
    CHART: "3c8d01a26bef661151078054648c1d26cb9db11a06377c293a64d07923c6e275",
    MODELS[0]: "e1203ef10a839336abd47c4c9778f6af861caae78ffaee2c95868328f2aa9ed8",
    MODELS[1]: "7b99177048b2257eb777cf4a77bbdb0cfeaeced7c4a8c2a57a9cc72c9b289c83",
}
# Literal chart targets, never taken from simulator output. BP1 is an input only.
TARGETS = {
    "bp2": (295, 5), "bp3": (250, 5), "p1a": (150, 20), "p1b": (150, 20),
    "k1a": (1.5, 20), "k1b": (1.5, 20), "k2": (18, 20),
}


class Vec(c.Structure):
    _fields_ = [("name", c.c_char_p), ("type", c.c_int), ("flags", c.c_short),
                ("real", c.POINTER(c.c_double)), ("imag", c.c_void_p), ("length", c.c_int)]


def load_inputs(source):
    return {path: (source / path).read_bytes() for path in SHA256 if (source / path).is_file()}


def checked_deck(inputs, *, mutated=False):
    for path, expected in SHA256.items():
        if path not in inputs:
            raise ValueError(f"Missing pinned asset: {path}")
        if hashlib.sha256(inputs[path]).hexdigest() != expected:
            raise ValueError(f"Unexpected SHA-256: {path}")

    def lines(path):
        return [line.strip() for line in inputs[path].decode("utf-8").splitlines()
                if line.strip() and not line.lstrip().startswith("*")]

    deck = lines(DECK)
    include_lines = [f".include {path}" for path in MODELS]
    if deck[:len(MODELS)] != include_lines or any(line.startswith(".") for line in deck[len(MODELS):]):
        raise ValueError("Unexpected deck directives.")
    flattened = ["Pinned 5F1 DC operating point"]
    for path in MODELS:
        model = lines(path)
        directives = [line.split()[0].lower() for line in model if line.startswith(".")]
        if directives != [".subckt", ".ends"]:
            raise ValueError("Unexpected model directives.")
        flattened.extend(model)
    elements = deck[len(MODELS):]
    original = "R11 BP2 BP3 22k"
    if elements.count(original) != 1:
        raise ValueError("Unexpected preamp dropper.")
    if mutated:
        elements[elements.index(original)] = "R11 BP2 BP3 220k"
    return flattened + elements + [".temp 27", ".op", ".end"]


def simulate(lib, deck):
    data = (c.c_char_p * (len(deck) + 1))(*(line.encode("ascii") for line in deck), None)
    if lib.ngSpice_Circ(data) != 0 or lib.ngSpice_Command(b"run") != 0:
        raise RuntimeError("ngspice could not calculate the operating point.")
    results = {}
    for name in ("bp1", *TARGETS):
        pointer = lib.ngGet_Vec_Info(name.encode("ascii"))
        if not pointer or pointer.contents.length != 1 or not pointer.contents.real:
            raise RuntimeError(f"Expected one real operating-point sample for {name}.")
        v = pointer.contents.real[0]
        if not math.isfinite(v):
            raise RuntimeError(f"Non-finite operating-point voltage for {name}.")
        results[name] = v
    if lib.ngSpice_Command(b"destroy all") != 0:
        raise RuntimeError("ngspice could not clear previous results.")
    return results


def qualify(source):
    inputs = load_inputs(source)
    deck = checked_deck(inputs)
    missing = {path: contents for path, contents in inputs.items() if path != MODELS[1]}
    try:
        checked_deck(missing)
    except ValueError as err:
        if str(err) != f"Missing pinned asset: {MODELS[1]}":
            raise
    else:
        raise RuntimeError("Missing model was not rejected.")

    spice = load_spice()
    out_callback = c.CFUNCTYPE(c.c_int, c.c_char_p, c.c_int, c.c_void_p)
    logs = []
    def collect(line, _ident, _user):
        logs.append(line.decode(errors="replace"))
        return 0
    send = out_callback(collect)
    spice.ngSpice_Init.argtypes = [out_callback, *([c.c_void_p] * 6)]
    if spice.ngSpice_Init(send, None, None, None, None, None, None) != 0:
        raise RuntimeError("Could not initialize ngspice.")
    spice.ngSpice_Circ.argtypes = [c.POINTER(c.c_char_p)]
    spice.ngSpice_Command.argtypes = [c.c_char_p]
    spice.ngGet_Vec_Info.argtypes = [c.c_char_p]
    spice.ngGet_Vec_Info.restype = c.POINTER(Vec)
    spice.ngSpice_Command(b"version")
    simulator = next((line.split("**", 1)[1].strip() for line in logs
                      if "** ngspice-" in line), "ngspice shared library")
    nominal = simulate(spice, deck)
    mutant = simulate(spice, checked_deck(inputs, mutated=True))
    replay = simulate(spice, deck)
    rows = {}
    for node, (target, tolerance) in TARGETS.items():
        rows[node] = {
            "chart_v": target, "acceptance_pct": tolerance,
            "nominal_v": round(nominal[node], 6), "mutant_v": round(mutant[node], 6),
            "nominal_pass": abs(nominal[node] / target - 1) <= tolerance / 100,
            "mutant_pass": abs(mutant[node] / target - 1) <= tolerance / 100,
        }
    signed_delta = mutant["bp3"] - nominal["bp3"]
    replay_error = max(abs(nominal[key] - replay[key]) for key in nominal)
    if (not all(row["nominal_pass"] for row in rows.values()) or rows["bp3"]["mutant_pass"]
            or signed_delta >= 0 or replay_error > 1e-9
            or not all(abs(r["bp1"] - 340) <= 1e-9 for r in (nominal, mutant, replay))):
        raise RuntimeError(f"DC comparison failed: {rows}; BP3 delta {signed_delta}; replay {replay_error}")
    return {
        "scope": "DC operating point only; no hardware measurement, AC or DSP",
        "revision": REVISION, "input_sha256": SHA256, "simulator": simulator,
        "temperature_c": 27, "imposed_bp1_v": 340, "probes": rows,
        "mutant": "R11 only, 22k to 220k", "bp3_mutant_minus_nominal_v": round(signed_delta, 6),
        "nominal_replay_max_error_v": replay_error,
        "missing_model_rejected_before_simulation": MODELS[1],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Local checkout of the pinned Circuit Codex revision")
    args = parser.parse_args()
    print(json.dumps(qualify(args.source), indent=2))
