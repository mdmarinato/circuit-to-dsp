"""Compare a native compressor built from a trusted Studio source in Linux test hosts."""

import argparse
from ctypes import CDLL, POINTER, Structure, byref, c_double, c_int
from hashlib import sha256
from http.server import HTTPServer
import json
from pathlib import Path
import subprocess
import sys
from threading import Thread
from urllib.request import Request, urlopen

import numpy as np
from pedalboard import load_plugin

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app import ConverterHandler
from scripts.check_leveler_plugin import command, render_clap, stats

RATE = 48000
FIXTURE = ROOT / "fixtures/factory/feedforward-compressor.cir"


class State(Structure):
    _fields_ = [(name, c_double) for name in ("env", "a", "r")]


def get_studio_c(raw):
    with HTTPServer(("127.0.0.1", 0), ConverterHandler) as server:
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            req = Request(f"http://127.0.0.1:{server.server_port}/circuit-graph", raw,
                          {"Content-Type": "text/plain"})
            with urlopen(req, timeout=15) as response:
                rec = json.load(response)
        finally:
            server.shutdown()
    assert rec["kind"] == "generated_compressor"
    assert rec["source_sha256"] == sha256(raw).hexdigest()
    c99 = rec["c_source"].encode("ascii")
    assert rec["c_sha256"] == sha256(c99).hexdigest()
    return c99


def make_oracle(out, c99):
    source, binary = out / "studio.c", out / "compressor-reference.so"
    source.write_bytes(c99)
    subprocess.run([*command("CC", "cc"), "-std=c99", "-Wall", "-Wextra", "-Werror", "-fPIC",
                    "-fno-fast-math", "-shared", source, "-lm", "-o", binary], check=True, timeout=60)
    lib = CDLL(str(binary))
    lib.compressor_init.argtypes, lib.compressor_init.restype = [POINTER(State), c_double], c_int
    lib.compressor_next.argtypes, lib.compressor_next.restype = [POINTER(State), c_double], c_double

    def process(samples, *, wet=1., input_gain=1., output_gain=1.):
        src = np.asarray(samples, dtype=np.float32)
        drives = src * np.float32(input_gain)
        state = State()
        active = byref(state)
        assert lib.compressor_init(active, RATE)
        output = np.fromiter((lib.compressor_next(active, float(x)) for x in drives),
                             dtype=np.float32, count=len(src))
        return np.clip((src + np.float32(wet) * (output - src)) * np.float32(output_gain), -1, 1)
    return process


def run_profile(source, dpf, out):
    out.mkdir(exist_ok=False)
    raw = source.read_bytes()
    c99 = get_studio_c(raw)
    render = make_oracle(out, c99)
    bundles = out / "plugins"
    subprocess.run([sys.executable, ROOT / "scripts/build_plugin.py", "--compressor", "--dpf",
                    dpf, "--output", bundles, source], check=True, timeout=180)
    manifest, = bundles.glob("*.build.json")
    record = json.loads(manifest.read_text())
    assert record["profile"] == "feed_forward_compressor"
    assert record["source_sha256"] == sha256(raw).hexdigest()
    assert record["generated_c99_sha256"] == sha256(c99).hexdigest()
    assert manifest.with_name(f"{record['plugin_name']}.c").read_bytes() == c99

    host = out / "render-clap"
    subprocess.run([*command("CXX", "c++"), "-std=c++17", "-Wall", "-Wextra", "-Werror",
                    "-I" + str(dpf), ROOT / "plugins/render_clap_mono.cpp", "-ldl", "-o", host],
                   check=True, timeout=90)
    name = record["plugin_name"]
    vst = load_plugin(str(bundles / (name + ".vst3")))
    clap = bundles / (name + ".clap")
    assert {"wet", "input_gain", "output_gain"} <= set(vst.parameters)
    threshold = record["detector"]["threshold_volts"]
    if not .05 <= threshold <= .5:
        raise ValueError("The host stimulus requires a threshold between 0.05 and 0.5 V.")
    # Equal signed peaks in each section make envelope timing directly
    # observable. A long loud burst leaves measurable gain reduction on a
    # subsequent low probe although the same probe alone remains unchanged.
    n = 96000
    polarity = np.where(np.arange(n) % 16 < 8, 1., -1.)
    signal = (polarity * np.repeat([threshold / 2, .9, threshold / 2, .74], [9600, 28800, 43200, 14400])).astype("<f4")
    expected = render(signal)
    actual = render_clap(host, clap, RATE, signal, out / "clap.f32")
    hosted = np.asarray(vst(signal, RATE, reset=True, buffer_size=197), dtype=np.float32)
    exact = {"clap": stats(actual, expected), "vst3": stats(hosted, expected)}
    assert np.array_equal(hosted, np.asarray(vst(signal, RATE, reset=True, buffer_size=641)))
    assert np.array_equal(actual[:9600], signal[:9600])
    plateau = float(np.mean(np.abs(actual[33000:37000])))
    assert 0 < plateau < .88
    first_probe = 38400
    assert abs(actual[first_probe]) < abs(signal[first_probe]) * .95
    assert abs(actual[78000]) >= abs(actual[first_probe])
    assert abs(actual[first_probe]) > 0

    for rate in (44100, 96000):
        assert np.array_equal(render_clap(host, clap, rate, signal, out / f"clap-{rate}.f32"), signal)
        assert np.array_equal(vst(signal, rate, reset=True), signal)

    # Gain staging is user-controlled and verifiable; no normalization or
    # makeup is applied. Give the host parameter ramps silence to settle.
    warm = np.r_[np.zeros(8192, dtype=np.float32), signal]
    vst.wet, vst.input_gain, vst.output_gain = .5, .75, .625
    automation = stats(np.asarray(vst(warm, RATE, reset=True, buffer_size=127))[8192:],
                       render(signal, wet=.5, input_gain=.75, output_gain=.625),
                       abs_tol=1e-5, rms_tol=3e-6)
    result = {
        "host_scope": "Linux headless CLAP loader and Pedalboard VST3, not a DAW or hardware result",
        "build": record, "frames": n, "compared_to_studio_c99": exact,
        "clap_reset_fresh_and_64_257_511_frame_partitioning": "bit exact",
        "vst3_reset_and_197_641_frame_partitioning": "bit exact",
        "outside_48k_44_1_and_96k": "bit-exact bypass on both hosts",
        "quiet_input_is_unchanged_at_neutral_parameters": True,
        "steady_loud_input_output": {"input_peak": .9, "mean_abs_output": plateau},
        "probe_first_and_recovered_output_peaks": [float(abs(actual[first_probe])), float(abs(actual[78000]))],
        "vst3_automated_wet_and_gain": automation,
    }
    (out / "qualification.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=FIXTURE)
    parser.add_argument("--dpf", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if not sys.platform.startswith("linux"):
        parser.error("This test host is qualified on Linux only.")
    run_profile(args.source.resolve(), args.dpf.resolve(), args.out.resolve())
