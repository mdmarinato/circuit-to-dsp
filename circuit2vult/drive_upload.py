"""Drive Studio demo: recognized model, same signal dry/wet, native export."""

import base64
import hashlib
import re

import numpy as np

from .compressor_upload import RATE, SECONDS, demo_input, wav_pcm16
from .drive_factory import compile_drive, emit_drive_c

_MODEL = re.compile(rb"^[ \t]*\.model[ \t]+[a-z0-9_]+[ \t]+d(?:[ \t(]|$)",
                    re.IGNORECASE | re.MULTILINE)


def is_drive_candidate(data):
    # Built-in model graph uploads without a custom .model stay on the
    # existing Vult path. Candidate routing never establishes admissibility.
    return bool(_MODEL.search(data))


def render_drive(model, dry):
    thermal, scale = model.thermal, model.scale

    def solve_batch(x):
        mag = np.abs(x)
        lo,hi = np.zeros_like(x),mag
        for _ in range(45):
            v = (lo+hi)*.5
            under = v+scale*np.sinh(v/thermal)<mag
            lo,hi = np.where(under,v,lo),np.where(under,hi,v)
        return np.copysign((lo+hi)*.5,x)

    v = solve_batch(dry)
    half = np.sinh(.5*v/thermal)
    area = .5*v*v+scale*(v*np.sinh(v/thermal)-2*thermal*half*half)
    delta = np.diff(dry)
    small = np.abs(delta)<1e-3
    out = np.empty_like(dry)
    out[0] = v[0]
    wet = out[1:]
    np.divide(np.diff(area),delta,out=wet,where=~small)
    wet[small] = solve_batch(.5*(dry[:-1][small]+dry[1:][small]))
    return out


def drive_artifacts(data):
    model = compile_drive(data)
    # Quantize the dry signal first, so its downloadable samples are the
    # exact same voltages the preview processed, with no makeup or rescaling.
    dry = np.rint(demo_input()*32767)/32767
    dry_wav, wet_wav = wav_pcm16(dry), wav_pcm16(render_drive(model,dry))
    source = emit_drive_c(model)
    digest = lambda payload: hashlib.sha256(payload).hexdigest()
    return {
        "kind":"generated_drive",
        "title":"Generated diode drive",
        "scope":"static_antiparallel_shockley_demo",
        "processing":"first_order_adaa",
        "temperature_c":27,
        "resistance_ohms":model.ohms,
        "isat_amperes":model.isat,
        "emission_coefficient":model.emission,
        "duration_s":SECONDS,
        "sample_rate_hz":RATE,
        "source_sha256":digest(data),
        "c_sha256":digest(source.encode("ascii")),
        "dry_wav_sha256":digest(dry_wav),
        "wav_sha256":digest(wet_wav),
        "c_source":source,
        "dry_wav":base64.b64encode(dry_wav).decode("ascii"),
        "wav":base64.b64encode(wet_wav).decode("ascii"),
    }
