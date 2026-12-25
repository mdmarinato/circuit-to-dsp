"""Verify one pinned external RC discharge against its analytic initial-state solution."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from circuit2dsp.spice_runtime import load_spice

SOURCE = "b0af1f455b541b8a8758b28114cdd0a5a59ebe1f"
DIGEST = "111f2a68e159f066b17e19e99f0cc1d94033263613a4a4a176274aa357dae85b"
STOP = .005
MAX_VOLTAGE_ERROR = .002
MAX_ENERGY_ERROR_J = 5e-8


def cases(raw):
    if sha256(raw).hexdigest() != DIGEST:
        raise ValueError("Use the exact pinned Spice-lite RC discharge deck.")
    return (
        ("literal", raw, 5., 1e-6),
        ("refined", raw.replace(b".tran 10u 5m uic", b".tran 5u 5m 0 5u uic"), 5., 1e-6),
        ("without_initial_condition", raw.replace(b".ic v(out)=5\n", b""), 0., 1e-6),
        ("with_operating_point", raw.replace(b".tran 10u 5m uic", b".tran 10u 5m"), 5., 1e-6),
        ("double_capacitance", raw.replace(b"C1 out 0 1u", b"C1 out 0 2u"), 5., 2e-6),
    )


def summarize(trace, initial, cap):
    if trace.ndim != 2 or trace.shape[1] != 2 or len(trace) < 3 or not np.isfinite(trace).all():
        raise ValueError("Expected a finite time and output-voltage trace.")
    t, v = trace.T
    if not (0 <= t[0] <= 1e-6 and abs(t[-1] - STOP) <= 1e-10 and np.all(np.diff(t) > 0)):
        raise ValueError("Incomplete or unordered transient trace.")
    res = 1000.
    error = float(np.max(abs(v - initial * np.exp(-t / (res * cap)))))
    if error > MAX_VOLTAGE_ERROR:
        raise ValueError("RC transient differs from the independent exponential.")
    grid, volt = (np.r_[0., t], np.r_[initial, v]) if t[0] > 0 else (t, v)
    energy_error = abs(float(np.trapezoid(volt**2 / res, grid)) + .5*cap*v[-1]**2 - .5*cap*initial**2)
    if energy_error > MAX_ENERGY_ERROR_J:
        raise ValueError("Stored energy does not close with the resistor dissipation.")
    return {"samples": len(t), "first_time_s": float(t[0]), "first_voltage_v": float(v[0]),
            "voltage_at_1ms_v": float(np.interp(.001, t, v)), "last_voltage_v": float(v[-1]),
            "max_analytic_error_v": error, "energy_residual_j": energy_error,
            "trace_sha256": sha256(trace.astype("<f8").tobytes()).hexdigest()}


def bench(raw):
    variants = cases(raw)
    lib = load_spice()
    if lib.ngSpice_Init(*([None] * 7)):
        raise RuntimeError("Could not initialize ngspice.")

    def command(line):
        if lib.ngSpice_Command(line.encode()):
            raise RuntimeError("ngspice command failed.")

    report = {}
    with TemporaryDirectory(prefix="spicelite-uic-") as tmp:
        deck, data = Path(tmp)/"reference.cir", Path(tmp)/"trace.txt"
        for name, body, initial, cap in variants:
            deck.write_bytes(body)
            data.unlink(missing_ok=True)
            try:
                command(f"source {deck}")
                command("set numdgt=16")
                command("set wr_singlescale")
                command("run")
                command(f"wrdata {data} v(out)")
                summary = summarize(np.loadtxt(data), initial, cap)
            finally:
                command("destroy all")
            report[name] = {"deck_sha256": sha256(body).hexdigest(), **summary}
    nominal = report["literal"]["voltage_at_1ms_v"]
    zero_delta = nominal - report["without_initial_condition"]["voltage_at_1ms_v"]
    cap_delta = report["double_capacitance"]["voltage_at_1ms_v"] - nominal
    if zero_delta < 1.8 or cap_delta < 1.1:
        raise ValueError("The state and capacitance controls did not distinguish the reference.")
    return {"upstream_commit": SOURCE, "scope": "offline voltage and energy, not a product import",
            "complete_qualification": False, "export_ready": False,
            "analytic_limit_v": MAX_VOLTAGE_ERROR, "energy_limit_j": MAX_ENERGY_ERROR_J,
            "controls_at_1ms_v": {"state_difference": zero_delta, "capacitance_difference": cap_delta},
            "cases": report}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    path = parser.parse_args().source
    with path.open("rb") as stream:
        raw = stream.read(4097)
    print(json.dumps(bench(raw), indent=2))


if __name__ == "__main__":
    main()
