"""Build a paired dry/wet Studio demo from a bounded compressor netlist."""

import base64
import hashlib
from io import BytesIO
import math
import re
import wave

import numpy as np

from .compressor_factory import compile_compressor, emit_compressor_c

RATE = 48000
SECONDS = 2
_RECT = re.compile(rb"^[ \t]*b[a-z_0-9]+[ \t]+[^ \t\r\n]+[ \t]+0[ \t]+v[ \t]*=[ \t]*abs\([ \t]*v\(",
                   re.IGNORECASE | re.MULTILINE)
_GAIN = re.compile(rb"\bv[ \t]*=[ \t]*exp\(", re.IGNORECASE)


def is_compressor_candidate(data):
    return bool(_RECT.search(data) and _GAIN.search(data))


def demo_input():
    """Audible original burst sequence, not a measured or uploaded recording."""
    dry = np.zeros(RATE * SECONDS)
    for begin, end, level, hz in ((.06,.37,.12,220),(.46,.86,.8,220),(1.04,1.9,.82,330)):
        start, stop = round(begin*RATE), round(end*RATE)
        t = np.arange(stop-start) / RATE
        edge = np.clip(np.minimum(t,(stop-start-1)/RATE-t)/.01,0,1)
        shape = .5-.5*np.cos(math.pi*edge)
        dry[start:stop] = level * shape * np.sin(math.tau*hz*t)
    return dry


def render_compressed(model, dry):
    env = 0.0
    attack = -math.expm1(-1 / (RATE * model.attack_seconds))
    release = -math.expm1(-1 / (RATE * model.release_seconds))
    wet = np.empty(len(dry))
    for i, x in enumerate(dry):
        gain = 1 if env <= model.threshold_volts else (
            env / model.threshold_volts)**(-model.reduction_exponent)
        wet[i] = x*gain
        mag = abs(float(x))
        env += (attack if mag > env else release) * (mag-env)
    return wet


def wav_pcm16(signal):
    frames = np.rint(np.clip(signal,-1,1)*32767).astype("<i2")
    stream = BytesIO()
    with wave.open(stream,"wb") as audio:
        audio.setparams((1,2,RATE,0,"NONE","not compressed"))
        audio.writeframes(frames.tobytes())
    return stream.getvalue()


def compressor_artifacts(data):
    model = compile_compressor(data)
    dry = demo_input()
    wet = render_compressed(model,dry)
    original, processed = wav_pcm16(dry), wav_pcm16(wet)
    source = emit_compressor_c(model)
    def digest(payload):
        return hashlib.sha256(payload).hexdigest()
    return {
        "kind":"generated_compressor",
        "title":"Generated feed-forward compressor",
        "scope":"generic_compressor_test_signal",
        "sample_rate_hz":RATE,
        "duration_s":SECONDS,
        "attack_ms":model.attack_seconds*1000,
        "release_ms":model.release_seconds*1000,
        "threshold_volts":model.threshold_volts,
        "ratio":model.ratio,
        "reduction_exponent":model.reduction_exponent,
        "source_sha256":digest(data),
        "c_sha256":digest(source.encode("ascii")),
        "wav_sha256":digest(processed),
        "dry_wav_sha256":digest(original),
        "c_source":source,
        "wav":base64.b64encode(processed).decode("ascii"),
        "dry_wav":base64.b64encode(original).decode("ascii"),
    }
