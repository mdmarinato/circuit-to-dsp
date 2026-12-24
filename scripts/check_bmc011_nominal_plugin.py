"""Compare the pinned fixed-OUT BMC011 CLAP/VST3 builds to Studio on Linux."""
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
from scripts.build_plugin import BMC011_NOMINAL_SHA256, DPF_REV, build
from scripts.check_leveler_plugin import command, render_clap, stats

SOURCE = ROOT / "web/references/bmc011_wave_animator.vult"
RATE = 48000
STUDIO_PROBE = r"""
require('./web/live-kernels.js');
require('./web/dsp-core.js');
const assert=require('node:assert/strict'),fs=require('node:fs');
assert.equal(liveSources.bmc011_wave_animator,fs.readFileSync(
    'web/references/bmc011_wave_animator.vult','utf8'));
const input=fs.readFileSync(0), out=Buffer.alloc(input.length);
const model=liveModels.module, state=model.init();
for(let i=0;i<input.length;i+=4) {
    const volts=model.sample(state,input.readFloatLE(i)*3,[50,200,600],0);
    out.writeFloatLE(monitorVoltage({mode:'module'},volts),i);
}
process.stdout.write(out);
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dpf", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    dest = args.out.resolve()
    dest.mkdir(exist_ok=False)
    dpf = args.dpf.resolve()
    bundles = dest / "plugins"
    # Reject an input that differs by one byte, before any plugin compilation.
    altered = dest / "different.vult"
    altered.write_bytes(SOURCE.read_bytes() + b"\n")
    try:
        build(altered, dpf, dest / "unexpected", bmc011_nominal=True)
    except ValueError as error:
        assert "exact nominal OUT" in str(error), str(error)
    else:
        raise AssertionError("Altered nominal source was accepted.")
    assert not (dest / "unexpected").exists()
    name = build(SOURCE, dpf, bundles, bmc011_nominal=True)
    manifest = json.loads((bundles / f"{name}.build.json").read_bytes())
    assert manifest["source_sha256"] == BMC011_NOMINAL_SHA256
    assert manifest["processor_cpp_sha256"] == sha256((bundles / f"{name}.cpp").read_bytes()).hexdigest()
    assert manifest["pot_ohms"] == [50000, 200000, 600000]
    assert manifest["probe"] == "OUT" and manifest["dc_coupled_model"]
    assert manifest["dpf_revision"] == DPF_REV
    host = dest / "render-clap"
    subprocess.run([*command("CXX", "c++"), "-std=c++17", "-Wall", "-Wextra", "-Werror",
                    "-I"+str(dpf), ROOT / "plugins/render_clap_mono.cpp", "-ldl", "-o", host],
                   check=True, timeout=90)
    # Technical stimulus: repeat held levels, then a slow ramp across thresholds;
    # both include quiet/DC input. Long enough to cross several slow-LFO wraps.
    x = np.tile(np.repeat([0, -.92, -.21, .1, .87, 0], 16000), 8).astype("<f4")
    x[-2*RATE:] = np.linspace(-1, 1, 2*RATE, dtype=np.float32)
    reference_run = subprocess.run(["node", "-e", STUDIO_PROBE], input=x.tobytes(),
                                   capture_output=True, cwd=ROOT, check=True, timeout=60)
    reference = np.frombuffer(reference_run.stdout, dtype="<f4")
    assert reference.shape == x.shape
    assert abs(float(reference[0]) - 0.3782369146) < 1e-7
    clappath = bundles / (name+".clap")
    vst = load_plugin(str(bundles / (name+".vst3")))
    assert not vst.parameters
    clap = render_clap(host, clappath, RATE, x, dest / "clap.f32")
    v1 = vst(x, RATE, buffer_size=257, reset=True)
    v2 = vst(x, RATE, buffer_size=64, reset=True)
    assert np.array_equal(v1, v2)
    assert np.array_equal(clap, v1)
    for rate in (44100, 96000):
        assert np.array_equal(x, render_clap(host, clappath, rate, x, dest / f"bypass-{rate}.f32"))
        assert np.array_equal(x, vst(x, rate, reset=True))
    report = {"scope": "Linux native test hosts and compiled Studio JS only; not physical or DAW qualification",
              "dpf_revision": DPF_REV, "rate_hz": RATE, "probe_samples": len(x), "channels": 1,
              "manifest": manifest, "stimulus_f32le_sha256": sha256(x.tobytes()).hexdigest(),
              "studio_f32le_sha256": sha256(reference.tobytes()).hexdigest(),
              "native_f32le_sha256": sha256(clap.astype("<f4").tobytes()).hexdigest(),
              "both_hosts_vs_studio": stats(clap, reference, abs_tol=1e-6, rms_tol=1e-7),
              "vst3_reblock_equal": True, "clap_vst3_equal": True, "bit_exact_bypass_hz": [44100, 96000]}
    (dest / "qualification.json").write_text(json.dumps(report, indent=2)+"\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
