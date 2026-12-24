"""Compare the exact external 4049 lab deck and gold table; never an import path."""
import argparse
import ctypes as c
import hashlib
import io
import json
from pathlib import Path
import sys

import numpy as np

if __package__:
    from .check_codex_5f1_dc import Vec, load_spice
else:
    from check_codex_5f1_dc import Vec, load_spice

REVISION = "480cd7ace5a50ca242fcfa73a3ca3a54c008ff40"
DECK, GOLD = "4049osc.cir", "4049osc.cir.prn"
SHA256 = {
    DECK: "17213048661e53c9922a071ebb1aa9f55f672e77ed91cf696cbc4588be973923",
    GOLD: "ae0b5e030d1d6de78c00e620758b3694ba5f1ecd97b906e441c98aed042fd3a1",
}
LIMITS = {"frequency_error_fraction": .001, "duty_error_fraction": .005, "output_extent_error_v": .02}


def verified(data, name):
    if hashlib.sha256(data).hexdigest() != SHA256[name]:
        raise ValueError(f"Unexpected SHA-256: {name}")
    return data.decode("ascii")


def adapted(data, *, uic):
    first, *raw = verified(data, DECK).splitlines()
    edits = {
        ".tran .05u 500u noop": ".tran .05U 500U 0 .05U" + (" uic" if uic else ""),
        ".options timeint method=gear abstol=1.0e-7 reltol=1.0e-6":
            ".options method=gear abstol=1.0e-7 reltol=1.0e-6",
        ".print tran precision=10 width=19 {v(8)+4} {v(5)+4} {v(1)+4} {v(3)+4}": None,
    }
    seen, deck = set(), [first]
    for line in raw:
        key = " ".join(line.lower().split())
        if key in edits:
            if key in seen:
                raise ValueError("Repeated adapter directive.")
            seen.add(key)
            if edits[key] is not None:
                deck.append(edits[key])
        else:
            if key.startswith(".") and key.split()[0] not in (".subckt", ".model", ".ends", ".end"):
                raise ValueError("Unexpected SPICE directive in pinned deck.")
            deck.append(line)
    if seen != set(edits):
        raise ValueError("Incomplete adapter.")
    return deck


def metrics(time, signal):
    if (len(time) < 2 or len(time) != len(signal) or not np.isclose(time[-1], .0005, atol=1e-9, rtol=0)
            or not np.all(np.diff(time) > 0) or not np.isfinite(time).all() or not np.isfinite(signal).all()):
        raise ValueError("Expected finite ordered data through 500 µs.")
    after = signal[time >= .0001]
    up = np.flatnonzero((signal[:-1] < 2.5) & (signal[1:] >= 2.5))
    down = np.flatnonzero((signal[:-1] > 2.5) & (signal[1:] <= 2.5))

    def crossings(indices):
        v = signal[indices]
        t = time[indices] + (2.5-v)*np.diff(time)[indices]/(signal[indices+1]-v)
        return t[t >= .0001]

    rise, fall = crossings(up), crossings(down)
    r = {"samples": len(time), "steady_rises": len(rise),
         "steady_min_v": float(after.min()), "steady_max_v": float(after.max())}
    if len(rise) >= 2:
        between = fall[(fall > rise[-2]) & (fall < rise[-1])]
        if len(between) != 1:
            raise ValueError("Expected a single falling edge.")
        period = rise[-1] - rise[-2]
        r.update(frequency_hz=float(1/period), duty=float((between[0]-rise[-2])/period))
    return r


def gold_metrics(data):
    rows = verified(data, GOLD).splitlines()
    if (rows[0].split() != ["Index", "TIME", "{V(8)+4}", "{V(5)+4}", "{V(1)+4}", "{V(3)+4}"]
            or rows[-1] != "End of Xyce(TM) Simulation"):
        raise ValueError("Unexpected gold table.")
    idx, time, v8 = np.loadtxt(io.StringIO("\n".join(rows[1:-1])), usecols=(0, 1, 2), unpack=True)
    if not np.array_equal(idx, np.arange(len(idx))):
        raise ValueError("Unordered reference samples.")
    return metrics(time, v8-4)


def qualify(folder):
    raw = (folder / DECK).read_bytes()
    gold = gold_metrics((folder / GOLD).read_bytes())
    decks = [adapted(raw, uic=flag) for flag in (True, False)]
    lib = load_spice()
    callback = c.CFUNCTYPE(c.c_int, c.c_char_p, c.c_int, c.c_void_p)
    messages = []

    @callback
    def collect(line, _ident, _user):
        messages.append(line.decode(errors="replace"))
        return 0

    lib.ngSpice_Init.argtypes = [callback, *([c.c_void_p]*6)]
    lib.ngSpice_Circ.argtypes = [c.POINTER(c.c_char_p)]
    lib.ngSpice_Command.argtypes = [c.c_char_p]
    lib.ngGet_Vec_Info.argtypes = [c.c_char_p]
    lib.ngGet_Vec_Info.restype = c.POINTER(Vec)
    if lib.ngSpice_Init(collect, None, None, None, None, None, None):
        raise RuntimeError("ngspice initialization failed.")
    lib.ngSpice_Command(b"version")
    engine = next((p.split("**", 1)[1].strip() for p in messages if "** ngspice-" in p), "ngspice")

    def run(deck):
        encoded = (c.c_char_p*(len(deck)+1))(*(x.encode("ascii") for x in deck), None)
        if lib.ngSpice_Circ(encoded) or lib.ngSpice_Command(b"run"):
            raise RuntimeError("ngspice could not run the adapted deck.")
        try:
            def vector(name):
                v = lib.ngGet_Vec_Info(name)
                if not v or not v.contents.real or v.contents.length < 2:
                    raise RuntimeError("Missing requested real vector.")
                return np.ctypeslib.as_array(v.contents.real, shape=(v.contents.length,))
            return metrics(vector(b"time"), vector(b"v(8)"))
        finally:
            if lib.ngSpice_Command(b"destroy all"):
                raise RuntimeError("ngspice plot cleanup failed.")

    uic, op = map(run, decks)
    errors = {
        "frequency_error_fraction": abs(uic.get("frequency_hz", 0)/gold["frequency_hz"] - 1),
        "duty_error_fraction": abs(uic.get("duty", 0) - gold["duty"]),
        "output_extent_error_v": max(abs(uic[k]-gold[k]) for k in ("steady_min_v", "steady_max_v")),
    }
    if (any(errors[k] > v for k, v in LIMITS.items()) or op["steady_rises"]
            or op["steady_max_v"] - op["steady_min_v"] > .001
            or not 2.09 <= op["steady_min_v"] <= op["steady_max_v"] <= 2.11):
        raise ValueError("Cross-engine or operating-point gate failed.")
    return {"scope": "external cross-engine numerical reference, not a product conversion or audio test",
            "revision": REVISION, "input_sha256": SHA256, "simulator": engine,
            "probe": "V(8) at 2.5 V crossings after 100 us", "xyce_gold": gold,
            "ngspice_uic": uic, "ngspice_operating_point_negative": op, "errors": errors, "limits": LIMITS}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Local directory with the exact deck and .prn table")
    print(json.dumps(qualify(parser.parse_args().source), indent=2))
