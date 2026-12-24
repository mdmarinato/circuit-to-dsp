#!/usr/bin/env python3
"""Check the pinned mono leveler VST3's non-unity controls at rate boundaries."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import platform
import re

NAME = "C2tworeservoirleveler5160d68d"
CONTROLS = (0.5, 0.75, 0.625)
BLOCKS = (31, 127)


def check_rates(plugin, np):
    plugin.wet, plugin.input_gain, plugin.output_gain = CONTROLS
    expected = np.resize(np.array(
        [-.5, .875, -.25, .125, -.0, 0., .625, -.75], dtype=np.float32), 16384)
    expected_bits = expected.tobytes()
    results = []
    for rate in (48000, 44100, 96000, 48000):
        for block in BLOCKS:
            output = np.asarray(plugin(expected.copy(), rate, buffer_size=block, reset=True))
            if output.shape != expected.shape or output.dtype != expected.dtype:
                raise ValueError("Unexpected VST3 shape or precision.")
            if not np.isfinite(output).all():
                raise ValueError("Non-finite VST3 output.")
            if (plugin.wet, plugin.input_gain, plugin.output_gain) != CONTROLS:
                raise ValueError("The host did not retain the non-unity controls.")
            delta = float(np.max(np.abs(output - expected)))
            if rate == 48000:
                if delta <= 0.25:
                    raise ValueError("48 kHz control did not distinguish active DSP from bypass.")
            elif output.tobytes() != expected_bits:
                raise ValueError(f"{rate} Hz did not preserve all float32 bits.")
            results.append({"rate_hz": rate, "buffer_frames": block, "max_abs_delta": delta})
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--module-sha256", required=True)
    args = parser.parse_args()
    if platform.system() != "Linux" or platform.machine() != "x86_64":
        parser.error("This test is scoped to Linux x86-64.")
    if not re.fullmatch("[0-9a-f]{64}", args.module_sha256):
        parser.error("Provide the independently recorded lowercase SHA-256.")
    bundle = args.bundle.resolve()
    module = bundle / "Contents" / "x86_64-linux" / f"{NAME}.so"
    if bundle.name != f"{NAME}.vst3" or not module.is_file() or any(
        p.is_symlink() or not (p.is_dir() or p == module) for p in bundle.rglob("*")
    ):
        parser.error("Expected the trusted owned leveler bundle with one Linux module.")
    if sha256(module.read_bytes()).hexdigest() != args.module_sha256:
        parser.error("VST3 module differs from the declared digest.")
    import numpy as np
    import pedalboard

    plugin = pedalboard.load_plugin(str(bundle))
    results = check_rates(plugin, np)
    if sha256(module.read_bytes()).hexdigest() != args.module_sha256:
        raise ValueError("VST3 module changed across the test.")
    print(json.dumps({
        "scope": "Linux Pedalboard VST3 in-memory mono probes; not an Ardour session",
        "pedalboard": pedalboard.__version__,
        "module_sha256": args.module_sha256,
        "wet_input_gain_output_gain": CONTROLS,
        "sample_count": 16384,
        "cases": results,
    }, indent=2))


if __name__ == "__main__":
    main()
