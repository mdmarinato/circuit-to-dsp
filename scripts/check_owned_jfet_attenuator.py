"""Numeric DC-only authored nJFET attenuator; not a production converter."""
import json
from math import copysign, isfinite
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


RS, RL = 1000, 10000
VTO, BETA, LAMBDA = -2.0, 0.00045, 0.025
GATES = (-1.6, -0.8, -0.4)
MAX_INPUT_V = 0.08
OUTPUT_LIMIT_V = 2e-7
KCL_LIMIT_A = 5e-10
MUTANT_FLOOR_V = 1e-3

# Independently transcribed literal SPICE primitives and nJFET model;
# no behavioral expression, generated circuit cards, or substitution of the
# analytical function. Only the declared gate test values are injected.
DECK = """Owned nJFET attenuator: DC only
Vin in 0 0
Rfeed in out 1000
Rload out 0 10000
Vgate gate 0 {gate}
J1 out gate 0 JOWN
.model JOWN NJF (LEVEL=1 VTO=-2 BETA=450u LAMBDA=0.025 RD=0 RS=0 IS=1e-18 CGS=0 CGD=0 TNOM=27)
.options reltol=1e-8 abstol=1e-15 vntol=1e-10
.temp 27
.end
"""
ORACLE = """
from circuit2dsp.spice_runtime import load_spice
from sys import argv
spice = load_spice()
spice.ngSpice_Init(*([None] * 7))
for cmd in ('source ' + argv[1], 'dc vin -0.08 0.08 0.01',
            'wrdata ' + argv[2] + ' v(in) v(out) vgate#branch'):
    if spice.ngSpice_Command(cmd.encode()):
        raise SystemExit(cmd)
"""


def channel(drain, gate, source, beta=BETA):
    """Symmetric gradual-channel model, only inside the predeclared triode gate."""
    low = min(drain, source)
    vds = abs(drain - source)
    vgs = gate - low
    if not -1.61 <= vgs <= -0.31 or not 0 <= vds <= MAX_INPUT_V:
        raise ValueError("JFET terminal voltages outside the declared reverse-gate window.")
    overdrive = vgs - VTO
    if not 0 <= vds < overdrive:
        raise ValueError("Only the triode window is claimed.")
    return copysign(beta * (2 * overdrive - vds) * vds * (1 + LAMBDA * vds),
                    drain - source)


def residual(vin, output, gate, beta=BETA):
    return (vin - output) / RS - output / RL - channel(output, gate, 0., beta)


def solve(vin, gate, beta=BETA):
    if not -MAX_INPUT_V <= vin <= MAX_INPUT_V or gate not in GATES:
        raise ValueError("Input or gate voltage outside this authored bench.")
    lo, hi = sorted((0.0, vin))
    for _ in range(52):
        mid = (lo + hi) / 2
        if residual(vin, mid, gate, beta) > 0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def oracle(gate):
    # Fresh shared-library process for each sweep. Only volts/amps are read.
    with TemporaryDirectory(prefix="owned-jfet-") as temporary:
        root = Path(temporary)
        source, result = root / "case.cir", root / "dc.txt"
        source.write_text(DECK.format(gate=gate))
        subprocess.run([sys.executable, "-c", ORACLE, str(source), str(result)],
                       cwd=Path(__file__).resolve().parents[1], check=True, timeout=15)
        rows = [tuple(map(float, line.split())) for line in result.read_text().splitlines()]
    if len(rows) != 17 or any(len(row) != 6 or not all(map(isfinite, row)) for row in rows):
        raise ValueError("Expected 17 complete DC points.")
    for index, (sweep, vin, sweep_out, output, sweep_gate, ig) in enumerate(rows):
        expected = (index - 8) * .01
        if max(abs(x - expected) for x in (sweep, vin, sweep_out, sweep_gate)) > 1e-10:
            raise ValueError("Independent DC sweep differs from the declared grid.")
        yield expected, output, ig


def check():
    max_error = max_kcl = max_ig = 0.0
    mutant_error = 0.0
    endpoints = {}
    for gate in GATES:
        endpoints[str(gate)] = []
        for vin, reference, ig in oracle(gate):
            predicted = solve(vin, gate)
            max_error = max(max_error, abs(predicted - reference))
            max_kcl = max(max_kcl, abs(residual(vin, reference, gate)))
            max_ig = max(max_ig, abs(ig))
            mutant_error = max(mutant_error, abs(solve(vin, gate, BETA / 2) - reference))
            if vin and (not 0 < reference / vin < 1):
                raise ValueError("Unexpected inversion or gain in the attenuator.")
            if abs(vin) == MAX_INPUT_V:
                endpoints[str(gate)].append({"vin_v": vin, "vout_v": reference, "ratio": reference / vin})
    if max_error >= OUTPUT_LIMIT_V or max_kcl >= KCL_LIMIT_A or max_ig >= 1e-10:
        raise ValueError(f"Native JFET comparison outside predeclared limits: {max_error}, {max_kcl}, {max_ig}")
    if mutant_error <= MUTANT_FLOOR_V:
        raise ValueError("Half-BETA mutation did not separate from the independent reference.")
    return {"scope": "owned_jfet_dc_only", "points": 51, "max_output_error_v": max_error,
            "max_kcl_residual_a": max_kcl, "max_gate_current_a": max_ig,
            "half_beta_max_error_v": mutant_error, "endpoints": endpoints, "hardware": "not_run"}


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
