"""Validate a synthetic NPN's DC terminal currents in two independent models."""

from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from circuit2dsp.spice_runtime import load_spice

DECK = """Owned NPN terminal holdout
Vb b 0 {vbe:.17g}
Vc c 0 0
Ve e 0 0
Q1 c b e test
.model test NPN(IS=8e-15 BF=160 BR=3 NF=1 NR=1{early})
.temp 27
.options tnom=27 gmin=1e-14 reltol=1e-10 abstol=1e-15 vntol=1e-12
.end
"""
BASE = np.array([.15, .42, .57, .62, .66, .71])
COLLECTOR = np.array([0, .02, .04, .06, .08, .10, .12, .14, .16, .18, .20,
                      .30, .40, .50, .60, .70, .80, .90, 1., 1.1, 1.2, 1.3, 1.4,
                      1.5, 1.6, 1.7, 1.8, 1.9, 2.])
COLLECTOR_SWEEPS = ((0, .20, .02), (.30, 2., .1))
VT = 300.15 * 8.617333262145e-5


def native(early):
    spice = load_spice()
    if spice.ngSpice_Init(*([None] * 7)):
        raise RuntimeError("Could not initialize libngspice.")

    def cmd(command):
        if spice.ngSpice_Command(command.encode()):
            raise RuntimeError(f"Native command failed: {command}")

    results = []
    with TemporaryDirectory(prefix="c2d-npn-dc-") as work:
        root = Path(work)
        deck, trace = root / "probe.cir", root / "probe.tsv"
        for vbe in BASE:
            deck.write_text(DECK.format(vbe=vbe, early=" VAF=32 VAR=8" if early else ""))
            grids = []
            try:
                cmd(f"source {deck}")
                cmd("set wr_singlescale")
                cmd("set numdgt=16")
                for a, b, step in COLLECTOR_SWEEPS:
                    trace.unlink(missing_ok=True)
                    cmd(f"dc vc {a} {b} {step}")
                    cmd(f"wrdata {trace} v(b) i(vb) i(vc) i(ve)")
                    grids.append(np.loadtxt(trace))
            finally:
                cmd("destroy all")
            data = np.vstack(grids)
            if (data.shape != (len(COLLECTOR), 5) or not np.isfinite(data).all()
                    or not np.allclose(data[:, 0], COLLECTOR, atol=2e-14, rtol=0)
                    or not np.allclose(data[:, 1], vbe, atol=2e-14, rtol=0)):
                raise ValueError("Native sweep did not produce the declared voltage grid.")
            results.append(-data[:, 2:])
    return np.asarray(results)


def independent(early, *, omit_reverse=False):
    # Currents into named base, collector and emitter. This is a static
    # two-junction topology with neither charge storage nor high injection.
    be = BASE[:, None]
    bc = be - COLLECTOR[None, :]
    forward = 8e-15 * np.expm1(be / VT)
    reverse = np.zeros_like(bc) if omit_reverse else 8e-15 * np.expm1(bc / VT)
    early_factor = (1 - bc / 32 - be / 8) if early else 1
    injection = (forward - reverse) * early_factor
    base = forward / 160 + reverse / 3
    collector = injection - reverse / 3
    return np.stack((base, collector, -base - collector), axis=-1)


def run():
    report = {}
    for early in (False, True):
        active = native(early)
        matched = independent(early)
        # Both representations retain the small simulator constants
        # difference; the resulting error is reported, not fitted out.
        absolute = np.abs(matched - active)
        values = {
            "peak_abs_a": np.max(absolute, axis=(0, 1)).tolist(),
            "peak_scaled_residual": float(np.max(absolute / (1e-10 + 2e-5 * np.abs(active)))),
            "native_kcl_a": float(np.max(np.abs(np.sum(active, axis=-1)))),
            "no_reverse_peak_error_a": float(np.max(np.abs(independent(early, omit_reverse=True) - active))),
            "wrong_early_peak_error_a": float(np.max(np.abs(independent(not early) - active))),
        }
        if not (values["peak_scaled_residual"] < 1 and values["native_kcl_a"] < 2e-12
                and values["no_reverse_peak_error_a"] > 1e-3
                and values["wrong_early_peak_error_a"] > 1e-4):
            raise ValueError(f"Synthetic NPN current bounds not met: {early=}, {values=}")
        report["early_voltage" if early else "no_early_voltage"] = values
    return {
        "scope": "authored electrical operating points; not a transistor datasheet or effect conversion",
        "source_template_sha256": sha256(DECK.encode()).hexdigest(),
        "points_per_model": len(BASE) * len(COLLECTOR),
        "terminals": ["base", "collector", "emitter"],
        "base_v": BASE.tolist(), "collector_v": COLLECTOR.tolist(), "models": report,
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, allow_nan=False))
