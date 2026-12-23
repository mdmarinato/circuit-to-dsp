"""Build fixed-pitch C99 and preview audio for the supported timer pair."""

import base64
from hashlib import sha256
from io import BytesIO
import math
import wave

import numpy as np

from .timer_pair import compile_timer_pair

RATE, SECONDS, SIZE, CUTOFF = 48000, 2, 4096, 18000


def wave_table(model):
    frequency = 1 / model.period
    k = np.arange(1, min(SIZE // 2 - 1, math.ceil(CUTOFF / frequency)), dtype=float)
    relative = (k * frequency / CUTOFF - .85) / .15
    taper = .5 + .5 * np.cos(np.pi * np.clip(relative, 0, 1))
    coefficients = -np.expm1(-2j * np.pi * k * model.duty) / (2j * np.pi * k)
    bins = np.zeros(SIZE // 2 + 1, dtype=complex)
    bins[1:1 + len(k)] = coefficients * taper
    samples = np.fft.irfft(bins, SIZE) * SIZE
    # Normalize by the analytic sum bound, which also bounds interpolated audio.
    samples *= .75 / (2 * np.sum(np.abs(bins)))
    samples = samples.astype("<f4")
    return np.append(samples, samples[0])


def preview_wav(model, table):
    frames = RATE * SECONDS
    fade = round(.012 * RATE)
    start = math.ceil(model.first_fall * RATE)
    phase = ((start / RATE - model.first_fall) / model.period) * SIZE
    step = SIZE / (RATE * model.period)
    pcm = np.zeros(frames, dtype="<i2")
    for n in range(start, frames):
        cell = int(phase)
        fraction = phase - cell
        a, b = float(table[cell]), float(table[cell + 1])
        value = a + fraction * (b - a)
        pcm[n] = round(value * min(1, (n - start) / fade, (frames - 1 - n) / fade) * 32767)
        phase += step
        if phase >= SIZE:
            phase -= SIZE
    file = BytesIO()
    with wave.open(file, "wb") as wav:
        wav.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        wav.writeframes(pcm.tobytes())
    return file.getvalue()


def render_c(model, table):
    rows = ",\n".join("    " + ", ".join(float(v).hex() + "f" for v in table[i:i + 6])
                      for i in range(0, len(table), 6))
    return f"""/* Generated fixed-pitch two-timer oscillator, ISO C99 (-lm).
 * An idealized timer pair, not a reconstruction of an integrated circuit.
 * The raw gate is a logic reference. Audio is the DC-free, tapered table
 * and starts on the first eligible sample. Apply a host fade when recording.
 */
#include <math.h>
#include <stdint.h>

#define TIMER_SIZE {SIZE}u
static const float timer_table[TIMER_SIZE + 1] = {{
{rows}
}};

typedef struct {{ uint32_t wait; double phase, step; }} TimerPairState;
static const double first_fall = {model.first_fall!r};
static const double period = {model.period!r};
static const double width = {model.pulse_width!r};

/* Events are evaluated on a half-open pulse interval [start,end). */
int timer_pair_gate(double seconds) {{
    if (!isfinite(seconds) || seconds < first_fall) return 0;
    return fmod(seconds - first_fall, period) < width;
}}

int timer_pair_init(TimerPairState *s, double sample_rate) {{
    if (!s || !isfinite(sample_rate) || sample_rate < 44100 || sample_rate > 96000)
        return 0;
    s->wait = (uint32_t)ceil(first_fall * sample_rate);
    s->phase = ((s->wait / sample_rate - first_fall) / period) * TIMER_SIZE;
    if (s->phase < 0) s->phase = 0;
    s->step = TIMER_SIZE / (sample_rate * period);
    return 1;
}}

/* No allocation, trigonometry or file I/O in the real-time sample path. */
double timer_pair_next(TimerPairState *s) {{
    if (s->wait) {{ --s->wait; return 0; }}
    const unsigned i = (unsigned)s->phase;
    const double f = s->phase - i;
    const double y = timer_table[i] + f * ((double)timer_table[i + 1] - timer_table[i]);
    s->phase += s->step;
    if (s->phase >= TIMER_SIZE) s->phase -= TIMER_SIZE;
    return y;
}}
"""


def timer_pair_artifacts(data):
    model = compile_timer_pair(data)
    table = wave_table(model)
    wav = preview_wav(model, table)
    source = render_c(model, table)
    return {
        "kind": "generated_timer_pair",
        "title": "Generated two-timer oscillator",
        "scope": "ideal_two_timer_fixed_pitch",
        "frequency_hz": 1 / model.period,
        "clock_hz": 1 / model.clock_period,
        "pulse_width_ms": 1000 * model.pulse_width,
        "first_trigger_ms": 1000 * model.first_fall,
        "trigger_division": model.division,
        "duty_cycle": model.duty,
        "sample_rate_hz": RATE,
        "duration_s": SECONDS,
        "source_sha256": sha256(data).hexdigest(),
        "wav_sha256": sha256(wav).hexdigest(),
        "c_sha256": sha256(source.encode("ascii")).hexdigest(),
        "c_source": source,
        "wav": base64.b64encode(wav).decode("ascii"),
    }
