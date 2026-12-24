"""Compare generated compressor DSP against an independent matched-ZOH SPICE deck."""

import ctypes as c
import json
import math
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from circuit2dsp.spice_runtime import load_spice
from circuit2vult.compressor_factory import compile_compressor, emit_compressor_c

SOURCE = (ROOT / "fixtures/factory/feedforward-compressor.cir").read_bytes()


class Vec(c.Structure):
    _fields_ = [("name", c.c_char_p), ("type", c.c_int), ("flags", c.c_short),
                ("real", c.POINTER(c.c_double)), ("imag", c.c_void_p), ("length", c.c_int)]


class State(c.Structure):
    _fields_ = [("env", c.c_double), ("a", c.c_double), ("r", c.c_double)]


def stimulus(rate):
    time = np.arange(round(.88 * rate)) / rate
    x = np.where(time >= .05, .125, 0.0)
    x[(time >= .10) & (time < .34)] = 1.0
    x[(time >= .64) & (time < .705)] = -.125
    for start, end, level in ((.705, .74, .5), (.76, .82, 1.0)):
        active = (time >= start) & (time < end)
        x[active] = level * np.sin(math.tau * 1000 * (time[active] - start))
    return time, x


def sample_held_output(time, drive, native_time, native_input, native_output, rate, step_factor):
    """Read the native right-hand ZOH output without interpolating across a jump."""
    if (native_time.ndim != 1 or len(native_time) < 2 or
            native_time.shape != native_input.shape or native_time.shape != native_output.shape or
            not all(np.isfinite(trace).all() for trace in (native_time, native_input, native_output)) or
            np.any(np.diff(native_time) <= 0)):
        raise ValueError("Invalid native SPICE output trace.")
    # Keep the existing 20 ns right-hand query. Any substituted native point
    # must be within one allowed solver step and before the next PWL ramp.
    query = time + 2e-8
    right = np.searchsorted(native_time, query, side="left")
    if np.any(right == len(native_time)):
        raise ValueError("Missing right-hand SPICE output sample.")
    ends = time + 1/rate - 1e-9
    right_times = native_time[right]
    if np.any(right_times - query > 1/rate/step_factor + 1e-12) or np.any(right_times >= ends):
        raise ValueError("Right-hand SPICE sample is outside the held interval.")
    if not np.allclose(native_input[right], drive, rtol=0, atol=1e-8):
        raise ValueError("Right-hand SPICE input does not match the held stimulus.")
    left = np.maximum(right - 1, 0)
    same_hold = (left != right) & (np.abs(native_input[left] - drive) <= 1e-8)
    result = native_output[right].copy()
    # Only interpolate between native points on the same input plateau.
    # If the left point is from before/inside the edge, take the verified
    # native right point, not a mix of the two differently driven outputs.
    a, b = left[same_hold], right[same_hold]
    weight = (query[same_hold] - native_time[a]) / (native_time[b] - native_time[a])
    result[same_hold] = native_output[a] + weight * (native_output[b] - native_output[a])
    return result


def spice_response(time, drive, rate, step_factor):
    # The only SPICE text this runner accepts comes from our checked-in fixture.
    # The server-side recognizer never calls this path. Replace ideal jumps
    # by a 1 ns ramp ending at the matching sample boundary.
    pwl = ["Vtest in 0 PWL(0 0"]
    for i in np.flatnonzero(np.diff(drive)) + 1:
        ts = time[i]
        pwl.append(f"+ {ts - 1e-9:.15g} {drive[i-1]:.17g} {ts:.15g} {drive[i]:.17g}")
    pwl.append(f"+ {time[-1]+1/rate:.15g} {drive[-1]:.17g})")
    src = SOURCE.decode("ascii").splitlines()[:-1] + pwl
    # Ngspice SPICE ingestion limits: continuation lines stay short.
    src += [".options reltol=1e-7 abstol=1e-11 vntol=1e-9", f".tran {1/rate:.15g} {time[-1]+1/rate:.15g} 0 {1/rate/step_factor:.15g} uic", ".end"]
    spice = load_spice()
    assert spice.ngSpice_Init(*([None] * 7)) == 0
    spice.ngGet_Vec_Info.argtypes = [c.c_char_p]
    spice.ngGet_Vec_Info.restype = c.POINTER(Vec)
    spice.ngSpice_Circ.argtypes = [c.POINTER(c.c_char_p)]
    contents = (c.c_char_p * (len(src) + 1))(*(r.encode() for r in src), None)
    assert spice.ngSpice_Circ(contents) == 0
    cmd = spice.ngSpice_Command
    assert cmd(b"run") == 0

    def vector(name):
        raw = spice.ngGet_Vec_Info(name.encode())
        if not raw or not raw.contents.real:
            raise ValueError(f"Missing SPICE trace for {name}.")
        v = raw.contents
        return np.ctypeslib.as_array(v.real, shape=(v.length,))

    times = vector("time")
    assert times[-1] >= time[-1] and len(times) > len(time)
    # The envelope is continuous and measured at n/fs, unlike OUT.
    try:
        points = (np.interp(time, times, vector("env"), left=0),
                  sample_held_output(time, drive, times, vector("in"), vector("out"),
                                     rate, step_factor))
    finally:
        cmd(b"destroy all")
    return tuple(points)


def native_backend(data, directory, name):
    src, lib = directory / (name+".c"), directory / (name+".so")
    src.write_text(emit_compressor_c(compile_compressor(data)))
    subprocess.run(["cc","-std=c99","-O2","-Wall","-Wextra","-Werror","-shared","-fPIC",
                    str(src),"-lm","-o",str(lib)],check=True)
    native = c.CDLL(str(lib))
    native.compressor_init.argtypes, native.compressor_init.restype = [c.POINTER(State),c.c_double], c.c_int
    native.compressor_next.argtypes, native.compressor_next.restype = [c.POINTER(State),c.c_double], c.c_double
    native.compressor_detector.argtypes, native.compressor_detector.restype = [c.POINTER(State)], c.c_double
    native.compressor_reset.argtypes, native.compressor_reset.restype = [c.POINTER(State)], None
    return native


def render(native, rate, src, blocksize):
    state = State()
    assert native.compressor_init(c.byref(state), rate)
    env = np.empty(len(src))
    signal = np.empty(len(src))
    for off in range(0,len(src),blocksize):
        for i in range(off,min(off+blocksize,len(src))):
            env[i] = native.compressor_detector(c.byref(state))
            signal[i] = native.compressor_next(c.byref(state),src[i])
    native.compressor_reset(c.byref(state))
    assert native.compressor_detector(c.byref(state)) == 0
    assert native.compressor_next(c.byref(state),.125) == .125
    assert native.compressor_next(c.byref(state),float("nan")) == 0
    return env,signal


def crossing(time, trace, edge, until, level, growing):
    indices = np.where((time >= edge) & (time < until))[0]
    for i in indices:
        a,b=trace[i],trace[i+1]
        if (a < level <= b) if growing else (a > level >= b):
            return time[i]+(time[i+1]-time[i])*(level-a)/(b-a)
    raise AssertionError("Expected detector crossing was missing.")


def amplitudes(time, env):
    # Use the *same* initial equilibrium correction in both traces.
    attack_i = np.searchsorted(time,.10)
    release_i = np.searchsorted(time,.34)
    attack_level = 1+(env[attack_i]-1)/math.e
    release_level = .125+(env[release_i]-.125)/math.e
    attack = crossing(time,env,.10,.30,attack_level,True)-.10
    release = crossing(time,env,.34,.62,release_level,False)-.34
    return 1000*attack, 1000*release


def gain_db(input, output):
    return 10*math.log10(np.dot(output,output)/np.dot(input,input))


def check(rate, native):
    time, x = stimulus(rate)
    env, y = render(native,rate,x,64)
    assert np.isfinite(y).all() and np.all(np.abs(y) <= np.abs(x)+1e-14)
    assert np.array_equal(y,render(native,rate,x,127)[1])
    assert np.array_equal(-y,render(native,rate,-x,1024)[1])
    base_e,base_y = spice_response(time,x,rate,8)
    ref_e,ref_y = spice_response(time,x,rate,16)
    # Very short PWL transitions are near sample boundaries. The input source
    # has settled at the reported sample; don't compare across discontinuities.
    convergence = tuple(float(np.max(np.abs(u-v))) for u,v in ((base_e,ref_e),(base_y,ref_y)))
    assert convergence[0] < .00005 and convergence[1] < .000075, (
        rate,convergence,time[np.argmax(np.abs(base_y-ref_y))])
    eenv = float(np.max(np.abs(env-ref_e)))
    eout = float(np.max(np.abs(y-ref_y)))
    assert eenv < .0002 and eout < .0003, (rate,eenv,eout)
    attack,release = amplitudes(time,env)
    a_spice,r_spice = amplitudes(time,ref_e)
    assert max(abs(attack-10),abs(release-80),abs(attack-a_spice),abs(release-r_spice)) < .05
    gain_errors = []
    for lo,hi in ((.72,.74),(.80,.82)):
        span = (time >= lo) & (time < hi)
        gain_errors.append(abs(gain_db(x[span],y[span])-gain_db(x[span],ref_y[span])))
    assert max(gain_errors)<.03
    return {"sample_rate_hz":rate,"attack_ms":attack,"release_ms":release,
            "refinement_max_deltas_volts":convergence,"ngspice_attack_ms":a_spice,"ngspice_release_ms":r_spice,
            "max_envelope_error_volts":eenv,"max_output_error_volts":eout,"max_burst_gain_error_db":max(gain_errors)}


def validate_grammar():
    for bad in [
        SOURCE.replace(b"Bcharge 0 env",b"Bcharge env 0"),
        SOURCE.replace(b"v(in)*v(gain)",b"v(rect)*v(gain)"),
        SOURCE.replace(b"Cdet env 0",b"Cdet gain 0"),
        SOURCE.replace(b"-0.75*",b"-1.02*"),
        SOURCE.replace(b".end",b".include secret.lib\n.end"),
    ]:
        try:
            compile_compressor(bad)
        except ValueError:
            continue
        raise AssertionError("Invalid program reached DSP export.")
    text = SOURCE.splitlines()
    renamed = b"\n".join([text[0],*reversed(text[1:-1]),text[-1]]).replace(b"env",b"detector")
    assert compile_compressor(renamed)==compile_compressor(SOURCE)


if __name__ == "__main__":
    validate_grammar()
    with TemporaryDirectory() as name:
        directory=Path(name)
        rate=48000
        native=native_backend(SOURCE,directory,"normal")
        mutant=native_backend(SOURCE.replace(b"80000",b"160000"),directory,"slow-release")
        control_time, control_signal = stimulus(rate)
        m=render(mutant,rate,control_signal,64)[0]
        m_release=1000*(crossing(control_time,m,.34,.61,
                                    .125+(m[np.searchsorted(control_time,.34)]-.125)/math.e,False)-.34)
        assert abs(m_release-160)<.05 and abs(m_release-80)>75
        for level in (.125,.25,.5,-1):
            _, y=render(native,rate,np.full(rate//3,level),64)
            expected=level*max(1,abs(level)/.25)**(-.75)
            assert abs(y[-1]-expected)<1e-10
        results=[]
        for rate in (44100,48000,96000):
            result=check(rate,native)
            results.append(result)
            print(f"Validated {rate} Hz",file=sys.stderr,flush=True)
    print(json.dumps({"scope":"generic_feedforward_compiled_C_vs_matched_ZOH_ngspice",
                      "rejected_topologies":5,"slow_release_mutant_ms":m_release,
                      "rates":results},indent=2))
