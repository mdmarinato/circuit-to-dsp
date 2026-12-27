"""Studio audition for the bounded two-reservoir leveler."""
import base64
import hashlib
import math
import re

import numpy as np

from .compressor_upload import RATE, wav_pcm16
from .memory_factory import compile_leveler, emit_leveler_c

SECONDS=4
_SOURCE = re.compile(rb"b[a-z0-9_]+", re.I)


def is_leveler_candidate(data):
    for line in data.splitlines():
        fields = line.split(None, 3)
        if len(fields) != 4 or not _SOURCE.fullmatch(fields[0]):
            continue
        gain = fields[3].lower()
        if gain.startswith(b"v=exp(-"):
            _, sep, rest = gain.partition(b"*v(")
            if sep and b"*v(" in rest.partition(b")-")[2]:
                return True
    return False


def demo():
    dry=np.zeros(SECONDS*RATE)
    for begin,end,level,hz in ((.12,.24,.92,261.6),(.24,.80,.12,440),
                               (1.8,2.75,.74,261.6),(2.75,3.7,.12,440)):
        start,stop=round(begin*RATE),round(end*RATE)
        t=np.arange(stop-start)/RATE
        edge=np.clip(np.minimum(t,(stop-start-1)/RATE-t)/.005,0,1)
        dry[start:stop]=level*(.5-.5*np.cos(math.pi*edge))*np.sin(math.tau*hz*t)
    return np.rint(dry*32767)/32767


def render(model,dry):
    fast=slow=0.
    a=-math.expm1(-1/(RATE*model.fast_seconds))
    b=-math.expm1(-1/(RATE*model.slow_seconds))
    wet=np.empty_like(dry)
    for i,x in enumerate(dry):
        mag=abs(float(x))
        wet[i]=x*math.exp(-model.fast_weight*fast-model.slow_weight*slow)
        fast+=a*(mag-fast)
        slow+=b*(mag-slow)
    return wet


def leveler_artifacts(data):
    model=compile_leveler(data)
    dry=demo()
    original,processed=wav_pcm16(dry),wav_pcm16(render(model,dry))
    source=emit_leveler_c(model)
    def digest(value):
        return hashlib.sha256(value).hexdigest()
    return {
        "kind":"generated_leveler",
        "title":"Generated two-reservoir leveler",
        "scope":"original_history_dependent_leveler_demo",
        "sample_rate_hz":RATE,
        "duration_s":SECONDS,
        "fast_ms":model.fast_seconds*1000,
        "slow_ms":model.slow_seconds*1000,
        "fast_weight":model.fast_weight,
        "slow_weight":model.slow_weight,
        "source_sha256":digest(data),
        "c_sha256":digest(source.encode("ascii")),
        "dry_wav_sha256":digest(original),
        "wav_sha256":digest(processed),
        "c_source":source,
        "dry_wav":base64.b64encode(original).decode("ascii"),
        "wav":base64.b64encode(processed).decode("ascii"),
    }
