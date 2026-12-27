"""Qualify a generated Schmitt CLAP on Linux against the exact Studio C99 voice."""

import argparse
import ctypes as c
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import wave

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.build_plugin import build, read_schmitt_artifacts


def reference(work, source):
    """Separate build: no MIDI adapter or DPF in this translation unit."""
    (work / "studio.c").write_text(source, encoding="ascii")
    (work / "oracle.c").write_text('''#include "studio.c"
static SchmittKeys keys;
static SchmittNote notes[49];
int start(double rate) {
    if (!schmitt_keys_init(&keys, rate)) return 0;
    for (int i=0; i<49; ++i) schmitt_keys_prepare(&notes[i],i+48,rate);
    return 1;
}
int note(int n) { return schmitt_keys_on(&keys,&notes[n-48]); }
void release(void) { schmitt_keys_off(&keys); }
void panic(void) { schmitt_keys_reset(&keys); }
void render(float *out, unsigned count) {
    for (unsigned i=0; i<count; ++i) out[i]=(float)schmitt_keys_next(&keys);
}
''')
    lib = work / "oracle.so"
    subprocess.run([os.environ.get("CC", "cc"), "-O2", "-std=c99", "-fno-fast-math",
                    "-fPIC", "-shared", str(work / "oracle.c"), "-lm", "-o", str(lib)], check=True)
    code = c.CDLL(str(lib))
    code.start.argtypes = [c.c_double]
    code.note.argtypes = [c.c_int]
    code.release.restype = code.panic.restype = code.render.restype = None
    code.render.argtypes = [c.POINTER(c.c_float), c.c_uint]
    return code


def expected(code, rate, frames, effective):
    assert code.start(rate)
    buf = (c.c_float * frames)()
    pos = 0
    for frame, command in [*effective, (frames, None)]:
        code.render(c.cast(c.byref(buf, pos * 4), c.POINTER(c.c_float)), frame - pos)
        pos = frame
        if command == "release":
            code.release()
        elif command == "panic":
            code.panic()
        elif command is not None and not code.note(command):
            raise RuntimeError(f"Oracle refused scheduled note at {frame}.")
    return np.ctypeslib.as_array(buf).copy()


def cases(rate):
    # Known effective schedules below are separate expectations, not a duplicate
    # MIDI adapter. All times are absolute frames even for partitions of one.
    start, cross = 53, 1300
    end = cross + math.ceil(.003 * rate)
    off, panic = 2107, 2301
    clean = [(start, 0x90, 60, 100), (cross, 0x90, 67, 99), (off, 0x90, 67, 0)]
    effective = [(start, 60), (cross, 67), (off, "release")]
    noise = [(3, 0x90, 47, 120), (4, 0x90, 97, 120), (63, 0x81, 60, 1),
             (cross + 21, 0x80, 60, 0), (cross + 22, 0xB1, 120, 0)]
    candidates = [(cross + 5, 0x91, 72, 77), (cross + 9, 0x92, 96, 70)]
    yield "control", clean, effective
    yield "pending_off", sorted(clean + noise + candidates + [(end-1, 0x82, 96, 0)]), effective
    yield "pending_panic", sorted(clean + noise + candidates + [(end-1, 0xB2, 123, 0)]), effective
    yield "latest_wins", sorted(clean + noise + candidates + [(off, 0x82, 96, 1)]), [
        (start, 60), (cross, 67), (end, 96), (off, "release")]
    yield "panic_on_release", clean + [(panic, 0xB0, 120, 0)], effective + [(panic, "panic")]
    # Same-frame insertion order deliberately opposed to ascending MIDI status.
    yield "same_frame_released", [(53, 0x90, 48, 1), (53, 0x80, 48, 1)], [(53, 48), (53, "release")]
    yield "same_frame_held", [(53, 0x80, 48, 1), (53, 0x90, 48, 1),
                              (54, 0x91, 48, 99), (65, 0x80, 48, 1), (off, 0xB1, 123, 0)], [
        (53, 48), (54, 48), (off, "release")]


def run(fixture, dpf, out, *, numeric_only=False):
    art = read_schmitt_artifacts(fixture)
    name = build(fixture, dpf, out / "native", schmitt=True)
    native = out / "native"
    rendered = out / "render.f32"
    report = {"profile": art["kind"], "host": "Linux headless CLAP MIDI",
              "build": json.loads((native / f"{name}.build.json").read_text()),
              "comparisons": [], "formats": ["CLAP"], "physical_match": "not tested"}
    assert (native / f"{name}.c").read_bytes() == art["voice_c_source"].encode("ascii")
    with TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        code = reference(tmp, art["voice_c_source"])
        host = tmp / "clap-host"
        subprocess.run([os.environ.get("CXX", "c++"), "-O2", "-std=c++17", "-I", str(dpf),
                        str(ROOT / "plugins/render_clap_schmitt.cpp"), "-ldl", "-o", str(host)], check=True)
        for rate in (44100, 48000, 96000, 32000):
            all_cases = list(cases(rate))
            if rate == 32000:
                all_cases = all_cases[:1]
            for label, events, effective in all_cases:
                frames = 4400
                data = "".join(" ".join(map(str, e)) + "\n" for e in events)
                subprocess.run([str(host), str(native / f"{name}.clap"), str(rate),
                                str(frames), str(rendered)], input=data, text=True, check=True)
                got = np.fromfile(rendered, dtype="<f4")
                want = np.zeros(frames, dtype="<f4") if rate == 32000 else expected(code, rate, frames, effective)
                if len(got) != frames or not np.isfinite(got).all():
                    raise RuntimeError("CLAP failed to provide every requested sample.")
                err = float(np.max(np.abs(got - want)))
                if err > 1e-7 or np.any(got[:53]) or np.any(got[-64:]):
                    raise RuntimeError(f"{label} @ {rate}: {err:g}, or wrong silence boundaries.")
                peak = float(np.max(np.abs(got)))
                if rate != 32000 and label not in {"same_frame_released"} and peak < 1e-3:
                    raise RuntimeError("Expected audible output.")
                report["comparisons"].append({"case": label, "rate": rate, "frames": frames,
                                              "max_abs_error": err, "peak": peak})
                if label == "control":
                    control = got.copy()
                if label in {"pending_off", "pending_panic"} and not np.array_equal(control, got):
                    raise RuntimeError(f"Canceled pending note changed output: {label}.")
                if label == "latest_wins" and (not np.array_equal(got[:1300 + math.ceil(.003 * rate)],
                                                                 control[:1300 + math.ceil(.003 * rate)])
                                               or np.array_equal(got, control)):
                    raise RuntimeError("Pending note was not promoted causally.")
        # Independent pitch check from the steady up-crossing intervals, not
        # just equality with a C implementation sharing its MIDI-to-Hz math.
        report["measured_a4_hz"] = {}
        for rate in (44100, 48000, 96000):
            subprocess.run([str(host), str(native / f"{name}.clap"), str(rate),
                            str(rate // 4), str(rendered)],
                           input="53 144 69 96\n", text=True, check=True)
            y = np.fromfile(rendered, dtype="<f4")[rate // 20:]
            indices = np.flatnonzero((y[:-1] <= 0) & (y[1:] > 0))
            crossings = indices - y[indices] / (y[indices + 1] - y[indices])
            hz = float(rate / np.mean(np.diff(crossings)))
            if not math.isclose(hz, 440, rel_tol=0.001):
                raise RuntimeError(f"A4 at {rate} measured {hz:g} Hz.")
            report["measured_a4_hz"][str(rate)] = hz

        if not numeric_only:
            notes = [60, 64, 67, 72, 76, 72, 67, 64, 60]
            events = []
            for i, note in enumerate(notes):
                frame = 1000 + i * 12000
                events.extend([(frame, 144, note, 96), (frame + 9500, 128, note, 0)])
            subprocess.run([str(host), str(native / f"{name}.clap"), "48000", "111000", str(rendered)],
                           input="".join(" ".join(map(str, e)) + "\n" for e in events), text=True, check=True)
            pcm = np.rint(np.fromfile(rendered, dtype="<f4") * 32767).astype("<i2")
            with wave.open(str(out / "schmitt-clap-demo.wav"), "wb") as f:
                f.setparams((1, 2, 48000, 0, "NONE", "not compressed"))
                f.writeframes(pcm.tobytes())
            report["demo_sha256"] = sha256((out / "schmitt-clap-demo.wav").read_bytes()).hexdigest()
    rendered.unlink()
    (out / "schmitt-clap.json").write_text(json.dumps(report, indent=2) + "\n")
    print(f"{len(report['comparisons'])} CLAP-to-C99 comparisons passed.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--dpf", type=Path, required=True)
    cli.add_argument("--out", type=Path, required=True)
    cli.add_argument("--fixture", type=Path, default=ROOT / "fixtures/factory/schmitt-oscillator.cir")
    cli.add_argument("--numeric-only", action="store_true", help="Run only technical comparisons; do not render a demo WAV.")
    options = cli.parse_args()
    options.out.mkdir(parents=True, exist_ok=False)
    run(options.fixture.resolve(), options.dpf.resolve(), options.out.resolve(), numeric_only=options.numeric_only)
