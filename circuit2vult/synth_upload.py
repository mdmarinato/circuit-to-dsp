"""Studio artifacts for an explicitly recognized autonomous oscillator."""

import base64
import hashlib
from io import BytesIO
import re
import wave

import numpy as np

from .schmitt_audio import design_audio, render_c
from .schmitt_factory import compile_profile

_SWITCH_MODEL = re.compile(rb"^[ \t]*\.model[ \t]+[^\r\n \t]+[ \t]+sw\b",
                           re.IGNORECASE | re.MULTILINE)
PREVIEW_RATE = 48000
PREVIEW_SECONDS = 2


def is_schmitt_candidate(data):
    """Route switch model decks to strict recognition, never by name or hash."""
    return _SWITCH_MODEL.search(data) is not None


def preview_wav(tap):
    # Accumulate sample phase in the same order as the generated C. No external
    # program, netlist execution, file I/O or audio system access is needed.
    steps = PREVIEW_RATE * PREVIEW_SECONDS
    pcm = np.empty(steps, dtype="<i2")
    cycle = len(tap.table) - 1
    phase, fade = tap.phase0, round(tap.rate * .015)
    for n in range(steps):
        cell = int(phase)
        delta = phase - cell
        value = tap.table[cell] + delta * (tap.table[cell + 1] - tap.table[cell])
        pcm[n] = round(value * min(1, n / fade, (steps - 1 - n) / fade) * 32767)
        phase += tap.step
        if phase >= cycle:
            phase -= cycle
    stream = BytesIO()
    with wave.open(stream, "wb") as out:
        out.setparams((1, 2, tap.rate, 0, "NONE", "not compressed"))
        out.writeframes(pcm.tobytes())
    return stream.getvalue()


def synth_artifacts(data):
    model = compile_profile(data)
    tap = design_audio(model, PREVIEW_RATE)
    source = render_c(tap)
    audio = preview_wav(tap)
    return {
        "kind": "generated_schmitt",
        "title": "Generated Schmitt oscillator",
        "scope": "fixed_pitch_audio_tap",
        "frequency_hz": model.frequency_hz,
        "sample_rate_hz": tap.rate,
        "duration_s": PREVIEW_SECONDS,
        "source_sha256": hashlib.sha256(data).hexdigest(),
        "c_sha256": hashlib.sha256(source.encode("ascii")).hexdigest(),
        "wav_sha256": hashlib.sha256(audio).hexdigest(),
        "c_source": source,
        "wav": base64.b64encode(audio).decode("ascii"),
    }
