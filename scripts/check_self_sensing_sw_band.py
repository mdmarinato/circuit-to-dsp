"""Measure numerical alias against an independently parameterized fine-period oracle."""

import argparse
import hashlib
import json
import math
from pathlib import Path

import numpy as np

from circuit2vult.native_self_sensing_sw_band import (
    DELAY_OUTPUT_SAMPLES, HALF, OVERSAMPLE, fir, probe,
)

# Tests are explicitly authored, not circuit reconstructions or music.
AUTHORED = b"""Authored ideal switch numerical qualification
Vref rail 0 7.7
Rsrc rail n 17k
Ct n 0 73n IC=0.7
S1 n 0 n 0 h OFF
.model h SW(RON=270 ROFF=6meg VT=3.6 VH=1.1)
.tran 1u 24m UIC
.end"""
DUNE_SHA = "a39f88eb62cd9e994acba310c56000217e0713633c7169535df76cd210271aef"
RATES = (44100, 48000, 96000)


def oracle(vdd, rp, cap, ron, roff, low, high, steps):
    """Independent phase worksheet (no calls to parser or candidate integral)."""
    off_r = rp * roff / (rp + roff)
    on_r = rp * ron / (rp + ron)
    upper_eq = vdd * off_r / rp
    lower_eq = vdd * on_r / rp
    tau_d, tau_c = on_r * cap, off_r * cap
    d = tau_d * math.log((high - lower_eq) / (low - lower_eq))
    c = tau_c * math.log((upper_eq - low) / (upper_eq - high))
    period = d + c
    phase = np.arange(steps) * period / steps
    discharge = phase < d
    y = np.empty(steps)
    y[discharge] = lower_eq + (high - lower_eq) * np.exp(-phase[discharge] / tau_d)
    y[~discharge] = upper_eq - (upper_eq - low) * np.exp(-(phase[~discharge] - d) / tau_c)
    return period, np.fft.rfft(y) / steps


def transfer(rate, freq, mode):
    if mode == "mean":
        return np.sinc(freq / rate)
    angles = 2 * np.pi * freq[:, None] * np.arange(-HALF, HALF + 1) / (rate * OVERSAMPLE)
    return np.sinc(freq / (rate * OVERSAMPLE)) * (np.cos(angles) @ fir(.40 if mode == "fir" else .90))


def measure(case, raw, args):
    pcm_count = 4096
    period, coef = oracle(*args, 262144)
    other_period, coarse = oracle(*args, 32768)
    assert period == other_period
    measurements = []
    for rate in RATES:
        top = int(np.ceil(rate * period / 2))
        f = np.arange(top) / period
        fc = coef[:top].copy()
        fc[1:] *= 2
        refinement_peak = abs(coarse[0] - coef[0]) + 2 * np.sum(abs(coarse[1:top] - coef[1:top]))
        t = np.arange(pcm_count) / rate
        harmonic = np.exp(2j * np.pi * f[:, None] * t)
        fund_rms = abs(fc[1]) / math.sqrt(2)
        passband = (f > 0) & (f <= .30 * rate)
        rows = dict(case=case, rate=rate, frequency_hz=1 / period,
                    oracle_refinement_peak_v=float(refinement_peak))
        for mode in ("mean", "fir", "underfilter"):
            tf = transfer(rate, f, mode)
            sampled = probe(raw, rate, pcm_count, mode=mode, aligned_steady=True)
            no_alias = np.real((fc * tf) @ harmonic)
            alias_rms = np.sqrt(np.mean((sampled - no_alias) ** 2))
            rows[mode + "_alias_dbc"] = float(20 * np.log10(alias_rms / fund_rms))
            if mode == "fir":
                band_error = np.linalg.norm(fc[passband] * (tf[passband] - 1))
                rows["passband_loss_rms_db"] = float(20 * np.log10(band_error / np.linalg.norm(fc[passband])))
        rows["fir_improvement_db"] = rows["mean_alias_dbc"] - rows["fir_alias_dbc"]
        measurements.append(rows)
    return measurements


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dune-literal", type=Path, required=True)
    args = p.parse_args()
    raw = args.dune_literal.read_bytes()
    if hashlib.sha256(raw).hexdigest() != DUNE_SHA:
        p.error("The original Dune literal does not match its frozen SHA.")
    cases = [
        ("authored_fast_dwell", AUTHORED, (7.7, 17000, 73e-9, 270, 6e6, 2.5, 4.7)),
        ("authored_wide_dwell", AUTHORED.replace(b"RON=270", b"RON=4400"),
         (7.7, 17000, 73e-9, 4400, 6e6, 2.5, 4.7)),
        ("dune_literal", raw, (10., 10000, 100e-9, 100., 1e9, 3., 7.)),
    ]
    rows = [m for case in cases for m in measure(*case)]
    dc_err = abs(np.sum(fir()) - 1)
    passed = bool(
        dc_err <= 1e-12 and DELAY_OUTPUT_SAMPLES == 32
        and all(r["oracle_refinement_peak_v"] <= 1e-5 and r["passband_loss_rms_db"] <= -43
                and r["fir_alias_dbc"] <= -65 for r in rows)
        and all(r["fir_improvement_db"] >= 15 and r["underfilter_alias_dbc"] > -65
                for r in rows if r["case"] == "dune_literal")
    )
    print(json.dumps({"pass": passed, "fir_dc": float(np.sum(fir())),
                      "delay_output_samples": DELAY_OUTPUT_SAMPLES, "oracle_points_per_cycle": [32768, 262144], "rows": rows}, indent=2))
    return not passed


if __name__ == "__main__":
    raise SystemExit(main())
