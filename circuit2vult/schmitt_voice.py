"""Emit a portable playable C99 voice from the browser's exact Fourier bytes."""

import hashlib
import struct

from .schmitt_audio import MAX_HARMONICS


def render_voice(instrument: bytes):
    spectrum = tuple(struct.iter_unpack("<ff", instrument))
    if len(spectrum) != MAX_HARMONICS:
        raise ValueError("Expected the complete keyboard spectrum.")
    rows = "\n".join(f"    {{{a.hex()}f, {b.hex()}f}}," for a, b in spectrum)
    digest = hashlib.sha256(instrument).hexdigest()
    return f"""/* Generated mono Schmitt instrument. Compiles as ISO C99, link -lm.
 * Fourier f32le SHA-256: {digest}
 * This transposes the steady electrical cycle. It is not a MIDI driver or plugin.
 * Prepare immutable note tables outside the audio callback. Keep their storage
 * alive until schmitt_keys_in_use returns false. Publish prepared notes safely
 * to your audio thread, then call on/off/next only from that thread.
 * Include this file in one translation unit; do not also link it separately.
 */
#include <math.h>
#include <stddef.h>

#define SCHMITT_KEYS_SIZE 8192u
#define SCHMITT_KEYS_PARTIALS {len(spectrum)}u
#define SCHMITT_KEYS_TAU 6.283185307179586476925286766559
static const float schmitt_partials[SCHMITT_KEYS_PARTIALS][2] = {{
{rows}
}};

typedef struct {{
    float sample[SCHMITT_KEYS_SIZE + 1u];
    double rate, step;
}} SchmittNote;

typedef struct {{
    const SchmittNote *note, *previous;
    double rate, phase, previous_phase, level, target, delta;
    unsigned ramp, blend, blend_frames;
}} SchmittKeys;

static int schmitt_keys_rate(double rate) {{
    return isfinite(rate) && rate >= 44100 && rate <= 96000;
}}

int schmitt_keys_prepare(SchmittNote *out, int midi, double rate) {{
    if (!out || !schmitt_keys_rate(rate) || midi < 48 || midi > 96) return 0;
    const double frequency = 440 * exp2((midi - 69) / 12.0);
    double weights[SCHMITT_KEYS_PARTIALS][2];
    unsigned count = 0;
    for (unsigned k = 1; k <= SCHMITT_KEYS_PARTIALS; ++k) {{
        const double relative = k * frequency / rate;
        if (relative >= .45) break;
        const double taper = relative <= .4 ? 1 : .5 + .5*cos((SCHMITT_KEYS_TAU/2)*((relative-.4)/.05));
        weights[k-1][0] = taper * schmitt_partials[k-1][0];
        weights[k-1][1] = taper * schmitt_partials[k-1][1];
        count = k;
    }}
    for (unsigned i = 0; i < SCHMITT_KEYS_SIZE; ++i) {{
        const double angle = SCHMITT_KEYS_TAU*i/SCHMITT_KEYS_SIZE;
        const double c = cos(angle), s = sin(angle);
        double a = 1, b = 0, sample = 0;
        for (unsigned k = 0; k < count; ++k) {{
            const double next = a*c-b*s;
            b = a*s+b*c;
            a = next;
            sample += weights[k][0]*a + weights[k][1]*b;
        }}
        out->sample[i] = (float)sample;
    }}
    out->sample[SCHMITT_KEYS_SIZE] = out->sample[0];
    out->rate = rate;
    out->step = SCHMITT_KEYS_SIZE * frequency / rate;
    return 1;
}}

int schmitt_keys_init(SchmittKeys *s, double rate) {{
    if (!s || !schmitt_keys_rate(rate)) return 0;
    *s = (SchmittKeys){{0}};
    s->rate = rate;
    s->blend_frames = (unsigned)ceil(.003*rate);
    return 1;
}}

/* Panic: immediate silence. Regular Note Off instead uses the release ramp. */
void schmitt_keys_reset(SchmittKeys *s) {{ schmitt_keys_init(s, s->rate); }}

int schmitt_keys_in_use(const SchmittKeys *s, const SchmittNote *note) {{
    return note && (s->note == note || s->previous == note);
}}

static void envelope(SchmittKeys *s, double target, double seconds) {{
    s->ramp = (unsigned)ceil(seconds*s->rate);
    s->target = target;
    s->delta = (target-s->level)/s->ramp;
}}

/* 1 on accepted note, 0 on invalid rate/data or while changing pitch.
 * A rapid host should queue the latest note and retry after 3 ms at most.
 * One note is held at a time, with a 3 ms crossfade between two pitches. */
int schmitt_keys_on(SchmittKeys *s, const SchmittNote *note) {{
    if (!note || note->rate != s->rate || !schmitt_keys_rate(note->rate) ||
        !isfinite(note->step) || note->step <= 0 || note->step >= SCHMITT_KEYS_SIZE/2u ||
        (s->previous && note != s->note)) return 0;
    if (s->note && s->note != note && s->level > 0) {{
        s->previous = s->note;
        s->previous_phase = s->phase;
        s->blend = 0;
    }}
    if (s->note != note) s->phase = 0;
    s->note = note;
    if (s->target != .7) envelope(s, .7, .008);
    return 1;
}}

void schmitt_keys_off(SchmittKeys *s) {{
    if (s->note && s->target != 0) envelope(s, 0, .018);
}}

static double read_note(const SchmittNote *note, double *phase) {{
    const unsigned i = (unsigned)*phase;
    const double f = *phase-i;
    const double x = note->sample[i] + f*((double)note->sample[i+1]-note->sample[i]);
    *phase += note->step;
    if (*phase >= SCHMITT_KEYS_SIZE) *phase -= SCHMITT_KEYS_SIZE;
    return x;
}}

/* Steady real-time path: constant work, no system calls, allocation or trig. */
double schmitt_keys_next(SchmittKeys *s) {{
    if (!s->note) return 0;
    double x = read_note(s->note, &s->phase);
    if (s->previous) {{
        const double mix = (double)s->blend/s->blend_frames;
        const double old = read_note(s->previous, &s->previous_phase);
        x = old + mix*(x-old);
        if (++s->blend >= s->blend_frames) s->previous = NULL;
    }}
    const double y = x*s->level;
    if (s->ramp) {{
        s->level += s->delta;
        if (--s->ramp == 0) {{
            s->level = s->target;
            if (s->target == 0) {{s->note = NULL; s->previous = NULL;}}
        }}
    }}
    return y;
}}
"""
