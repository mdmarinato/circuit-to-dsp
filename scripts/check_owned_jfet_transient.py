"""Numerical response of an authored loaded nJFET with an external capacitor."""
from bisect import bisect_left
import hashlib
import json
from math import isfinite
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from scripts.check_owned_jfet_attenuator import residual, solve

VIN = 0.06
CAP = 100e-9
MAX_ERROR_V = 2e-6
MAX_CHARGE_ERROR_C = 2e-12
MUTANT_FLOOR_V = 5e-3
STEP = 1e-7
# Rises .20–.21 ms, falls .70–.72 ms, always reverse-biased.
PROBES_US = (100, 200, 205, 210, 220, 240, 300, 650, 700, 710, 720, 735, 810, 950)

# Native J model and an explicit capacitor; no generated behavioral law.
DECK = """Owned JFET capacitor response, numeric only
Vin in 0 DC 0.06
Rfeed in out 1k
Rload out 0 10k
Cload out 0 100n
Vgate gate 0 PWL(0 -1.6 200u -1.6 210u -0.4 700u -0.4 720u -1.6 1m -1.6)
J1 out gate 0 JOWN
.model JOWN NJF (LEVEL=1 VTO=-2 BETA=450u LAMBDA=0.025 RD=0 RS=0 IS=1e-18 CGS=0 CGD=0 TNOM=27)
.options reltol=1e-8 abstol=1e-15 vntol=1e-10
.temp 27
.end
"""
RUN = """
from circuit2dsp.spice_runtime import load_spice
from sys import argv
spice = load_spice()
spice.ngSpice_Init(*([None] * 7))
for cmd in ('source ' + argv[1], 'tran 0.2u 1m 0 0.2u',
            'set numdgt=15', 'wrdata ' + argv[2] + ' v(gate) v(out)'):
    if spice.ngSpice_Command(cmd.encode()):
        raise SystemExit(cmd)
"""


def gate(t):
    if t <= 200e-6 or t >= 720e-6:
        return -1.6
    if t < 210e-6:
        return -1.6 + 1.2 * ((t - 200e-6) / 10e-6)
    if t <= 700e-6:
        return -0.4
    return -0.4 - 1.2 * ((t - 700e-6) / 20e-6)


def integrated():
    output = solve(VIN, -1.6)
    wanted = {us * 10: us for us in PROBES_US}
    values = {}
    for tick in range(max(wanted) + 1):
        t = tick * STEP
        if tick in wanted:
            values[wanted[tick]] = output

        def rate(time, v):
            return residual(VIN, v, gate(time)) / CAP

        k1 = rate(t, output)
        k2 = rate(t + STEP / 2, output + STEP * k1 / 2)
        k3 = rate(t + STEP / 2, output + STEP * k2 / 2)
        k4 = rate(t + STEP, output + STEP * k3)
        output += STEP * (k1 + 2 * k2 + 2 * k3 + k4) / 6
    return values


def trace():
    with TemporaryDirectory(prefix="owned-jfet-tran-") as directory:
        path = Path(directory)
        deck, result = path / "input.cir", path / "numeric.tsv"
        deck.write_text(DECK)
        subprocess.run([sys.executable, "-c", RUN, str(deck), str(result)],
                       cwd=Path(__file__).resolve().parents[1], check=True, timeout=15)
        rows = [tuple(map(float, line.split())) for line in result.read_text().splitlines()]
    if not 4000 < len(rows) < 50000 or any(len(r) != 4 or not all(map(isfinite, r)) for r in rows):
        raise ValueError("Incomplete independent transient trace.")
    if any(r[0] != r[2] for r in rows) or any(a[0] >= b[0] for a, b in zip(rows, rows[1:])):
        raise ValueError("Independent traces must share increasing timestamps.")
    return [r[0] for r in rows], [r[1] for r in rows], [r[3] for r in rows]


def check():
    times, gates, outputs = trace()
    predicted = integrated()
    maximum = 0.0

    def sample(vector, t):
        right = bisect_left(times, t)
        a, b = times[right - 1:right + 1]
        return vector[right - 1] + (vector[right] - vector[right - 1]) * (t - a) / (b - a)

    for us in PROBES_US:
        t = us * 1e-6
        if abs(gate(t) - sample(gates, t)) >= 1e-8:
            raise ValueError("Gate probes disagree with the declared control waveform.")
        maximum = max(maximum, abs(predicted[us] - sample(outputs, t)))
    # Integrated KCL on the independent native trace, over consecutive
    # probe intervals. Do not differentiate a simulator's printed samples.
    charge_error = 0.0
    for start, end in zip(PROBES_US, PROBES_US[1:]):
        a, b = start * 1e-6, end * 1e-6
        inner = [(t, v, vg) for t, v, vg in zip(times, outputs, gates) if a < t < b]
        left, right = sample(outputs, a), sample(outputs, b)
        rows = [(a, left, gate(a)), *inner, (b, right, gate(b))]
        currents = [residual(VIN, v, vg) for _, v, vg in rows]
        charge = sum((y[0] - x[0]) * (i + j) / 2
                     for x, y, i, j in zip(rows, rows[1:], currents, currents[1:]))
        charge_error = max(charge_error, abs(CAP * (right - left) - charge))
    mutant = max(abs(sample(outputs, 220e-6) - solve(VIN, -.4)),
                 abs(sample(outputs, 735e-6) - solve(VIN, -1.6)))
    if not maximum < MAX_ERROR_V or not charge_error < MAX_CHARGE_ERROR_C or not mutant > MUTANT_FLOOR_V:
        raise ValueError(f"Transient qualification failed: {maximum=}, {charge_error=}, {mutant=}")
    return {"scope": "authored_jfet_external_cap_transient_only", "deck_sha256": hashlib.sha256(DECK.encode()).hexdigest(),
            "probes": len(PROBES_US), "max_output_error_v": maximum,
            "max_kcl_charge_error_c": charge_error, "zero_cap_error_v": mutant, "hardware": "not_run"}


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
