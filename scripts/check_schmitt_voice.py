"""Compare a downloaded Schmitt C99 instrument with its source Fourier data."""
import argparse
import ctypes as c
import json
from pathlib import Path
import re
import subprocess
import tempfile

import numpy as np


class Note(c.Structure):
    _fields_ = [("sample", c.c_float*8193), ("rate", c.c_double), ("step", c.c_double)]


class State(c.Structure):
    _fields_ = [("note", c.POINTER(Note)), ("previous", c.POINTER(Note)),
                *[(x, c.c_double) for x in ("rate", "phase", "previous_phase", "level", "target", "delta")],
                *[(x, c.c_uint) for x in ("ramp", "blend", "blend_frames")]]


def compiled(source, directory):
    helper = Path(directory, "host.c")
    helper.write_text("""
#include "schmitt.c"
void render(SchmittKeys *state, double *output, unsigned count) {
    for(unsigned i=0;i<count;i++) output[i]=schmitt_keys_next(state);
}
""")
    Path(directory, "schmitt.c").write_bytes(source)
    target = Path(directory, "voice.so")
    subprocess.run(["cc", "-std=c99", "-pedantic", "-Wall", "-Wextra", "-Werror", "-O2",
                    "-shared", "-fPIC", str(helper), "-lm", "-o", str(target)], check=True)
    lib = c.CDLL(str(target))
    sp, nptr = c.POINTER(State), c.POINTER(Note)
    lib.schmitt_keys_init.argtypes = [sp, c.c_double]
    lib.schmitt_keys_prepare.argtypes = [nptr, c.c_int, c.c_double]
    lib.schmitt_keys_on.argtypes = [sp, nptr]
    lib.schmitt_keys_in_use.argtypes = [sp, nptr]
    lib.schmitt_keys_off.argtypes = lib.schmitt_keys_reset.argtypes = [sp]
    lib.schmitt_keys_off.restype = lib.schmitt_keys_reset.restype = None
    lib.render.argtypes = [sp, c.POINTER(c.c_double), c.c_uint]
    lib.render.restype = None
    return lib


def samples(lib, state, count, block=128):
    out = np.empty(count)
    for pos in range(0, count, block):
        dst = out[pos:].ctypes.data_as(c.POINTER(c.c_double))
        lib.render(c.byref(state), dst, min(block, count-pos))
    return out


def check(source, partials):
    # Exact f32 browser data and C initialized hex constants must agree,
    # including sign, coefficient order and magnitude for all partials.
    pairs = re.findall(rb"    \{([-+a-f0-9x.p]+)f, ([-+a-f0-9x.p]+)f\},", source)
    declared = np.array([[float.fromhex(a.decode()),float.fromhex(b.decode())]
                         for a,b in pairs], dtype="<f4")
    assert declared.tobytes() == partials.tobytes()
    with tempfile.TemporaryDirectory() as directory:
        lib = compiled(source,directory)
        report = []
        for rate in (44100,48000,96000):
            pitches = (57,69,93)
            tables = [Note() for _ in pitches]
            assert not lib.schmitt_keys_init(c.byref(State()),float("nan"))
            assert not lib.schmitt_keys_prepare(c.byref(Note()),47,rate)
            assert not lib.schmitt_keys_prepare(c.byref(Note()),97,rate)
            for midi,table in zip(pitches,tables):
                assert lib.schmitt_keys_prepare(c.byref(table),midi,rate)
            for midi,table in zip(pitches,tables):
                state = State()
                assert lib.schmitt_keys_init(c.byref(state),rate)
                assert lib.schmitt_keys_on(c.byref(state),c.byref(table))
                attack = samples(lib,state,int(np.ceil(rate*.008)))
                assert attack[0] == 0 and state.level == .7
                wave = samples(lib,state,rate)
                hz = int(440*2**((midi-69)/12))
                spectrum = np.fft.rfft(wave)/rate
                peak = float(np.abs(wave).max())
                assert peak < .421
                assert np.argmax(abs(spectrum)) == hz
                highest = min(256,int(.45*rate/hz))
                harmonic_bins = hz*np.arange(1,highest+1)
                relative = harmonic_bins/rate
                taper = .5 + .5*np.cos(np.pi*np.clip((relative-.4)/.05,0,1))
                target = .7*np.linalg.norm(partials[:highest],axis=1)*taper
                error = float(np.max(np.abs(2*np.abs(spectrum[harmonic_bins]) - target)))
                assert error < 1e-4
                energy = float(np.sum(abs(spectrum)**2))
                spurs = max(0,float((energy-np.sum(abs(spectrum[harmonic_bins])**2))/energy))
                assert spurs < 1e-7
                lib.schmitt_keys_off(c.byref(state))
                samples(lib,state,int(np.ceil(rate*.018)))
                assert not lib.schmitt_keys_in_use(c.byref(state),c.byref(table))
                assert not samples(lib,state,128).any()
                report.append(dict(rate=rate,midi=midi,hz=hz,peak=peak,
                                   worst_harmonic_error=error,non_harmonic_ratio=spurs))

            def sequence(block):
                s = State()
                assert lib.schmitt_keys_init(c.byref(s),rate)
                first,second,third = [c.byref(t) for t in tables]
                assert lib.schmitt_keys_on(c.byref(s),first)
                a = samples(lib,s,911,block)
                assert lib.schmitt_keys_on(c.byref(s),second)
                assert all(lib.schmitt_keys_in_use(c.byref(s),p) for p in (first,second))
                assert not lib.schmitt_keys_on(c.byref(s),third)
                b = samples(lib,s,500,block)
                assert not lib.schmitt_keys_in_use(c.byref(s),first)
                assert lib.schmitt_keys_on(c.byref(s),third)
                lib.schmitt_keys_off(c.byref(s))
                d = samples(lib,s,2000,block)
                assert d[-1] == 0
                lib.schmitt_keys_reset(c.byref(s))
                assert not samples(lib,s,31,block).any()
                return np.concatenate([a,b,d])
            assert np.array_equal(sequence(1),sequence(257))
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("fourier", type=Path)
    args = parser.parse_args()
    print(json.dumps(check(args.source.read_bytes(),
                           np.frombuffer(args.fourier.read_bytes(),dtype="<f4").reshape(-1,2))))
