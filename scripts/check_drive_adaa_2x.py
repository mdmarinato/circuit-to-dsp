"""Offline 2x FIR experiment around unchanged native ADAA; numeric only."""
import ctypes as c
from hashlib import sha256
import json
from tempfile import TemporaryDirectory

import numpy as np

from scripts.check_factory_drive import FIXTURE, ORACLE, State, native, reference
from scripts.check_drive_nyquist_alias import BINS, FS, LIMITS, N, ORDERS, db_power, fold

TAPS, BETA = 255, 8.6
MID = (TAPS - 1) // 2
UP = 2
H = 0.5 * np.sinc(0.5 * (np.arange(TAPS) - MID)) * np.kaiser(TAPS, BETA)
H /= np.sum(H)


def periodic_fir(input_):
    """Steady-state causal convolution of the periodic laboratory probe."""
    return np.fft.irfft(np.fft.rfft(input_) * np.fft.rfft(H, n=len(input_)), n=len(input_))


def drive_period(lib, probe):
    state = State()
    lib.drive_next(c.byref(state), probe[-1])
    return np.array([lib.drive_next(c.byref(state), value) for value in probe])


def response(f):
    return abs(np.exp(-2j * np.pi * f * np.arange(TAPS) / (UP * FS)) @ H)


def power(samples):
    return abs(np.fft.rfft(samples) / len(samples))**2


def run():
    vin, out = reference(ORACLE)
    rows = []
    with TemporaryDirectory(prefix="c2d-adaa-up-") as root:
        lib, generated_sha256 = native(root, FIXTURE.read_bytes(), "owned-drive-2x-probe")
        for center in BINS:
            hz = FS * center / N
            folded = [fold(k * center) for k in ORDERS]
            assert len(set(folded)) == len(folded) and not {0, center, N//2}.intersection(folded)
            x = 1.3 * np.sin(2 * np.pi * center * np.arange(N) / N)
            zero_stuffed = np.zeros(UP * N)
            zero_stuffed[::UP] = x
            interpolated = UP * periodic_fir(zero_stuffed)
            y2 = periodic_fir(drive_period(lib, interpolated))[::UP]
            y1 = drive_period(lib, x)
            raw = np.array([lib.drive_transfer(value) for value in x])
            hi = 1.3 * np.sin(2 * np.pi * center * np.arange(N * 64) / (N * 64))
            ref = abs(np.fft.rfft(np.interp(hi, vin, out))[center] / len(hi))**2
            pp = {key: power(v) for key, v in (("no_adaa", raw), ("adaa_1x", y1), ("adaa_2x", y2))}

            def folded_power(key):
                return np.sum(pp[key][folded])

            measurements = {
                k: {"folded_dbc": db_power(folded_power(k) / v[center]),
                    "fundamental_loss_db": -db_power(v[center] / ref)}
                for k, v in pp.items()
            }
            baseline = measurements["no_adaa"]["folded_dbc"]
            for key in measurements:
                item = measurements[key]
                item["folded_relative_reduction_db"] = baseline - item["folded_dbc"]
                item["folded_absolute_reduction_db"] = db_power(folded_power("no_adaa") / folded_power(key))
            two = measurements["adaa_2x"]
            rows.append({"hz": hz, "bin": center, "folded_bins": folded,
                         "fir_nominal_gain_db_one_pass": db_power(response(hz)**2),
                         "fir_image_gain_db_one_pass": db_power(response(FS-hz)**2),
                         "models": measurements, "gates": {
                             "folded_relative_reduction": two["folded_relative_reduction_db"] >
                                 LIMITS["alias_reduction_db_min"],
                             "fundamental_retention": two["fundamental_loss_db"] <=
                                 LIMITS["fundamental_loss_db_max"],
                         }})
    return {"scope": "owned_static_drive_offline_2x_numeric_experiment", "reused_probes_not_holdout": True,
            "rates_hz": [FS, FS * UP, FS * 64], "interpolation_and_decimation": {
                "taps_each": TAPS, "kaiser_beta": BETA, "cutoff_hz": FS / 2,
                "normalized_dc": float(H.sum()), "coefficient_encoding": "IEEE binary64 big-endian",
                "coefficient_sha256": sha256(H.astype(">f8").tobytes()).hexdigest(),
                "combined_fir_group_delay_host_frames": 2 * MID / UP,
                "estimated_fir_products_per_host_direct_after_zero_skipping": 2 * TAPS,
                "adaa_evaluations_per_host": UP, "runtime_benchmarked": False,
            }, "generated_c_sha256": generated_sha256, "runs": rows,
            "status": "matched" if all(all(r["gates"].values()) for r in rows) else "not_matched"}


if __name__ == "__main__":
    result = run()
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result["status"] == "matched" else 1)
