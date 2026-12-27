"""Generate a zero-phase audio tap from the proven Schmitt electrical model."""

import argparse
import cmath
from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path

import numpy as np

from .schmitt_factory import MAX_BYTES, Oscillator, compile_profile

RATES = {44100, 48000, 96000}
MIN_TABLE_SIZE = 4096
MAX_HARMONICS = 256


@dataclass(frozen=True)
class AudioTap:
    table: tuple[float, ...]
    harmonics: tuple[complex, ...]
    dc: float
    gain: float
    rate: int
    step: float
    phase0: float


def segment_integral(duration, tau, rail, amplitude, omega):
    ew = -1j * omega
    flat = duration if omega == 0 else (cmath.exp(ew * duration) - 1) / ew
    decay = ew - 1 / tau
    return rail * flat + amplitude * (cmath.exp(decay * duration) - 1) / decay


def coefficient(model: Oscillator, k: int):
    """Fourier coefficient of the *loaded* square output, before audio scaling."""
    top, bottom = model.charge_duration, model.discharge_duration
    period = top + bottom
    omega = math.tau * k / period
    a = (model.low - model.charge_level) * model.charge_divider
    b = (model.high - model.discharge_level) * model.discharge_divider
    return (segment_integral(top, model.charge_tau, model.charge_level, a, omega)
            + cmath.exp(-1j * omega * top)
            * segment_integral(bottom, model.discharge_tau, model.discharge_level, b, omega)) / period


def design_audio(model, rate: int):
    if rate not in RATES:
        raise ValueError("This audio pilot supports 44100, 48000 or 96000 Hz.")
    f = model.frequency_hz
    upper = min(MAX_HARMONICS, math.floor(.45 * rate / f))
    coefs = []
    for k in range(1, upper + 1):
        relative = k * f / rate
        u = max(0.0, min(1.0, (relative - .4) / .05))
        coefs.append(coefficient(model, k) * .5 * (1 + math.cos(math.pi * u)))
    # Keep interpolation error small even when low pitch retains 256 partials.
    size = max(MIN_TABLE_SIZE, 1 << (128 * upper - 1).bit_length())
    # All bins are evaluated at their original phase. The raised-cosine cut
    # has no group delay; this is a steady-cycle projection, not transient filtering.
    spectrum = np.zeros(size // 2 + 1, dtype=np.complex128)
    spectrum[1:upper+1] = np.asarray(coefs) * size
    wave = np.fft.irfft(spectrum, n=size).tolist()
    peak = max(map(abs, wave))
    if not math.isfinite(peak) or peak <= 0:
        raise ValueError("Unable to scale the generated audio table.")
    gain = .6 / peak
    return AudioTap(tuple(v * gain for v in (*wave, wave[0])), tuple(coefs),
                    coefficient(model, 0).real, gain, rate,
                    size * f / rate, model.initial_phase * f * size)


def render_c(tap: AudioTap):
    rows = ",\n".join("    " + ", ".join(format(v, ".17g") for v in tap.table[i:i+6])
                       for i in range(0, len(tap.table), 6))
    return f"""/* Generated C99 audio tap, separate from the Schmitt electrical probe.
 * Centered, level-normalized and band-limited in steady state. No MIDI or
 * input processing; a separate generated table is required for each rate.
 */
#define TABLE_LENGTH {len(tap.table)-1}
static const double wavetable[TABLE_LENGTH+1] = {{
{rows}
}};
typedef struct {{ double phase; }} SchmittAudio;

int schmitt_audio_init(SchmittAudio *s, unsigned sample_rate) {{
    if (sample_rate != {tap.rate}u) return 0;
    s->phase = {tap.phase0!r};
    return 1;
}}

double schmitt_audio_next(SchmittAudio *s) {{
    const unsigned cell = (unsigned)s->phase;
    const double fraction = s->phase - cell;
    const double sample = wavetable[cell] + fraction * (wavetable[cell+1] - wavetable[cell]);
    s->phase += {tap.step!r};
    if (s->phase >= TABLE_LENGTH) s->phase -= TABLE_LENGTH;
    return sample;
}}
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("circuit", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--rate", type=int, choices=sorted(RATES), default=48000)
    args = parser.parse_args()
    try:
        if args.output.suffix != ".c":
            raise ValueError("Expected a .c output path.")
        with args.circuit.open("rb") as handle:
            data = handle.read(MAX_BYTES + 1)
        model = compile_profile(data)
        tap = design_audio(model, args.rate)
        code = render_c(tap).encode("ascii")
        with args.output.open("xb") as handle:
            handle.write(code)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps({"scope": "schmitt_rc_audio_tap_fixed_pitch",
                      "sample_rate_hz": tap.rate, "frequency_hz": model.frequency_hz,
                      "harmonics": len(tap.harmonics),
                      "source_sha256": hashlib.sha256(data).hexdigest(),
                      "c_sha256": hashlib.sha256(code).hexdigest()}))


if __name__ == "__main__":
    main()
