"""Check an authored fixed-position passive divider against math and ngspice."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from circuit2dsp.converter import analyze_netlist
from scripts.report_rc_fidelity import impulse
from scripts.spice_decks import ac_responses

FIXTURE = ROOT / "fixtures/factory/loaded-pot-quarter.cir"
RS, RT, RL = 1000, 100000, 33000


def voltage_ratio(position, loaded=True):
    lower = position * RT
    if loaded:
        lower = lower * RL / (lower + RL)
    return lower / (RS + (1 - position) * RT + lower)


def deck(body):
    return ".netlist\n" + body.strip() + "\n.end\n"


def main():
    # These independent oracle decks are literal, not generated from the
    # analyzed fixture. Exact endpoints use node-equivalence topology.
    literal = {
        0.0: "Rs in t 1k\nRp t 0 100k\nRload out 0 33k\nVshort out 0 0",
        0.25: "Rs in t 1k\nRupper t out 75k\nRlower out 0 25k\nRload out 0 33k",
        0.5: "Rs in t 1k\nRupper t out 50k\nRlower out 0 50k\nRload out 0 33k",
        0.75: "Rs in t 1k\nRupper t out 25k\nRlower out 0 75k\nRload out 0 33k",
        1.0: "Rs in out 1k\nRp out 0 100k\nRload out 0 33k",
    }
    decks = {f"p{p}": deck(body) for p, body in literal.items()}
    decks["unloaded_quarter"] = deck(literal[.25].rsplit("\n", 1)[0])
    decks["reversed_quarter"] = decks["p0.75"]
    # Same network should stay real and flat across this band.
    oracle = ac_responses(decks, [20, 1000, 20000])
    assert all(abs(v - voltage_ratio(.25, False)) < 2e-8 for v in oracle["unloaded_quarter"])
    assert abs(oracle["unloaded_quarter"][1] - oracle["p0.25"][1]) > .05
    assert abs(oracle["reversed_quarter"][1] - oracle["p0.25"][1]) > .2

    rows = []
    for p in literal:
        measured = oracle[f"p{p}"]
        expected = voltage_ratio(p)
        assert all(abs(v - expected) < 2e-8 for v in measured)
        row = {"position": p, "ideal_unloaded_zero_source_ohms_gain": p,
               "unloaded_same_source_gain": voltage_ratio(p, False),
               "loaded_analytic_gain": expected, "ngspice_gain": measured[1].real,
               "max_ngspice_error": max(abs(v-expected) for v in measured)}
        if p == 0:
            # The wiper IS return; do not fake a finite component or a
            # separate output node in the generic R-only graph.
            row["vult_scope"] = "not exported: output aliased to ground"
        else:
            if p == .25:
                netlist = FIXTURE.read_bytes()
            elif p == 1:
                netlist = deck("R1 in out 1000\nR2 out 0 100000\nR3 out 0 33000").encode()
            else:
                netlist = deck(f"R1 in top 1000\nR2 top out {round((1-p)*RT)}\n"
                               f"R3 out 0 {round(p*RT)}\nR4 out 0 33000").encode()
            source = analyze_netlist(netlist)["source"]
            waveform, kernel_hash = impulse(source)
            gain = float(waveform[0])
            assert np.max(np.abs(waveform[1:])) < 1e-12
            assert max(abs(gain-v) for v in measured) < 2e-8
            row.update(vult_gain=gain, max_vult_ngspice_error=max(abs(gain-v) for v in measured),
                       vult_sha256=sha256(source.encode()).hexdigest(), kernel_sha256=kernel_hash)
        rows.append(row)
    print(json.dumps({"fixture_sha256": sha256(FIXTURE.read_bytes()).hexdigest(),
                      "scope": "fixed ideal resistors; independent ngspice and compiled Vult, not hardware",
                      "source_ohms": RS, "track_ohms": RT, "load_ohms": RL,
                      "frequency_hz": [20, 1000, 20000], "rows": rows}, indent=2))


if __name__ == "__main__":
    main()
