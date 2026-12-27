"""Offline voltage-only experiment for the already-inspected ideal RC oscillator."""

from dataclasses import dataclass
from math import ceil

import numpy as np

from .native_self_sensing_sw import inspect
from .native_self_sensing_sw_c99 import RATES

OVERSAMPLE = 8
FIR_LENGTH = 513
HALF = FIR_LENGTH // 2
DELAY_OUTPUT_SAMPLES = HALF // OVERSAMPLE
MAX_OUTPUT_VALUES = 8192


def fir(rate_fraction=.40):
    """Symmetric unit-DC Kaiser FIR, frequency expressed in output-rate units."""
    k = np.arange(-HALF, HALF + 1)
    norm_cutoff = rate_fraction / OVERSAMPLE
    taps = 2 * norm_cutoff * np.sinc(2 * norm_cutoff * k) * np.kaiser(FIR_LENGTH, 8.6)
    return taps / np.sum(taps)


@dataclass(frozen=True)
class VoltageIntegral:
    start_v: float
    end_v: float
    initial_v: float
    hi_v: float
    lo_v: float
    high_tau: float
    low_tau: float
    first_close: float
    discharge: float
    period: float

    @classmethod
    def from_source(cls, raw):
        q = inspect(raw)["ideal_analytical_timing"]
        return cls(q["upper_v"], q["lower_v"], q["initial_v"], q["off_equilibrium_v"],
                   q["on_equilibrium_v"], q["off_tau_s"], q["on_tau_s"], q["first_close_s"],
                   q["discharge_s"], q["period_s"])

    @staticmethod
    def _area(t, initial, goal, tau):
        """Integral of the exponential from phase origin to t, in volt seconds."""
        return goal * t - (initial - goal) * tau * np.expm1(-t / tau)

    def _cycle_area(self, t):
        d = np.minimum(t, self.discharge)
        c = np.maximum(t - self.discharge, 0.)
        return (self._area(d, self.start_v, self.lo_v, self.low_tau)
                + self._area(c, self.end_v, self.hi_v, self.high_tau))

    def cumulative(self, t):
        """Primitive from physical startup. Negative time represents held IC."""
        t = np.asarray(t, dtype=float)
        since_close = np.maximum(t - self.first_close, 0.)
        startup = self._area(np.clip(t, 0., self.first_close),
                             self.initial_v, self.hi_v, self.high_tau)
        cycle_count = np.floor(since_close / self.period)
        return (startup + np.minimum(t, 0.) * self.initial_v
                + cycle_count * self._cycle_area(self.period)
                + self._cycle_area(np.remainder(since_close, self.period)))

    def centered_mean(self, centers, width):
        centers = np.asarray(centers, dtype=float)
        return (self.cumulative(centers + width / 2) - self.cumulative(centers - width / 2)) / width


def probe(raw, rate, count, *, mode="fir", aligned_steady=False):
    """Return finite numeric voltages; aligned mode is for steady alias tests only.

    Normal output index n represents (n-32)/rate for the FIR's delayed
    aperture-center convention. Negative modeled times hold the initial
    voltage, solely to define prehistory. For interval-only n is centered
    on n/rate. Aligned steady mode instead measures from first close.
    """
    if type(rate) is not int or rate not in RATES or type(count) is not int or not 0 < count <= MAX_OUTPUT_VALUES:
        raise ValueError("Unsupported bounded numerical sampling request.")
    q = VoltageIntegral.from_source(raw)
    if (q.period < 8 / rate or max(q.period, q.first_close) > 60
            or min(q.discharge, q.period - q.discharge) < .001 / rate):
        raise ValueError("Timing outside the bounded native numerical lab.")
    warmup_cycles = max(2, ceil((HALF + .5) / (OVERSAMPLE * rate * q.period)))
    offset = q.first_close + warmup_cycles * q.period if aligned_steady else 0.
    if mode == "mean":
        return q.centered_mean(offset + np.arange(count) / rate, 1 / rate)
    if mode not in ("fir", "underfilter"):
        raise ValueError("Unknown numerical filter mode.")
    start = -HALF if aligned_steady else -2 * HALF
    k = np.arange(start, start + OVERSAMPLE * (count - 1) + FIR_LENGTH)
    aperture = 1 / (OVERSAMPLE * rate)
    means = q.centered_mean(offset + k * aperture, aperture)
    return np.convolve(means, fir(.40 if mode == "fir" else .90), mode="valid")[::OVERSAMPLE]
