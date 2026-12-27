"""Qualify the exact Sallen–Key gain download in local Linux plugin hosts."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
from pedalboard import load_plugin

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.build_plugin import DPF_REV, build
from scripts.check_leveler_plugin import command, render_clap, stats

SOURCE_SHA = "0a978f7d0cb05f5a36e47718102838b7d0f55a574641d39525c0bf9de7045289"
RATE = 48000


def oracle(samples):
    # H(s)=1.6/(1+0.00014*s+1e-8*s²); substitute the 48 kHz bilinear map.
    k = 2 * RATE
    p, q = 0.00014 * k, 1e-8 * k * k
    denom = 1 + p + q
    b0, b1, b2 = (1.6*n/denom for n in (1, 2, 1))
    a1, a2 = (2-2*q)/denom, (1-p+q)/denom
    previous_x = older_x = previous_y = older_y = 0.
    out = np.empty(samples.shape, dtype=np.float64)
    for i, sample in enumerate(samples):
        x = float(sample)
        y = b0*x + b1*previous_x + b2*older_x - a1*previous_y - a2*older_y
        out[i] = y
        older_x, previous_x, older_y, previous_y = previous_x, x, previous_y, y
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("download", type=Path)
    parser.add_argument("--dpf", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    raw = args.download.read_bytes()
    if sha256(raw).hexdigest() != SOURCE_SHA:
        raise ValueError("Use the exact nominal Vult file downloaded from Studio.")
    dest = args.out.resolve()
    dest.mkdir(exist_ok=False)
    dpf = args.dpf.resolve()
    bundles = dest / "plugins"
    name = build(args.download.resolve(), dpf, bundles)
    host = dest / "render-clap"
    subprocess.run([*command("CXX", "c++"), "-std=c++17", "-Wall", "-Wextra", "-Werror",
                    "-I"+str(dpf), ROOT / "plugins/render_clap_mono.cpp", "-ldl", "-o", host],
                   check=True, timeout=90)
    src = np.zeros(48000, dtype="<f4")
    src[0] = .18
    src[500:9500] = .05
    src[9500:18000] = -.075
    t = np.arange(24000)/RATE
    src[18000:42000] = .10*np.sin(2*np.pi*(40*t + 7960*t*t))
    expected = oracle(src)
    assert np.max(abs(expected)) < .25 and abs(expected[8000] - .08) < 2e-8
    clap_path = bundles / (name+".clap")
    vst_path = bundles / (name+".vst3")
    vst = load_plugin(str(vst_path))
    assert {"wet", "input_gain", "output_gain"} <= set(vst.parameters)
    clap = render_clap(host, clap_path, RATE, src, dest / "clap.f32")
    v1 = vst(src, RATE, buffer_size=257, reset=True)
    v2 = vst(src, RATE, buffer_size=64, reset=True)

    def compare(a, b):
        return stats(a, b, abs_tol=2e-5, rms_tol=2e-6)

    report = {"source_sha256": SOURCE_SHA, "dpf_revision": DPF_REV, "rate_hz": RATE,
              "channels": 1, "probe_samples": len(src), "oracle_peak": float(np.max(abs(expected))),
              "clap_vs_analytic": compare(clap, expected), "vst3_vs_analytic": compare(v1, expected),
              "vst3_block_invariance": compare(v1, v2), "clap_vs_vst3": compare(clap, v1),
              "scope": "Linux test hosts only; no commercial DAW or physical device"}
    for rate in (44100, 96000):
        assert np.array_equal(src, render_clap(host, clap_path, rate, src, dest / f"bypass-{rate}.f32"))
        assert np.array_equal(src, vst(src, rate, reset=True))
    report["bit_exact_bypass_hz"] = [44100, 96000]
    (dest / "qualification.json").write_text(json.dumps(report, indent=2)+"\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
