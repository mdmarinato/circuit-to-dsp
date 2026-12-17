"""Exercise both independent channels and all automated controls on a native VST3."""
from pathlib import Path
import sys

import numpy as np
from pedalboard import load_plugin


def check(bundle):
    fx = load_plugin(str(bundle.resolve()))
    t = np.arange(24000) / 48000
    tone = np.float32(.025 * np.sin(2 * np.pi * 440 * t))
    signal = np.stack([tone, np.zeros_like(tone)])
    wet = fx(signal, 48000)
    assert wet.shape == signal.shape and np.isfinite(wet).all()
    assert np.max(abs(wet[1])) < 1e-6
    assert np.max(abs(wet[0] - tone)) > .01
    assert np.allclose(fx(signal[::-1].copy(), 48000), wet[::-1], atol=1e-6)
    fx.input_gain = 0.
    assert np.max(abs(fx(signal, 48000)[:, -512:])) < 1e-5
    fx.wet = 0.
    fx.output_gain = .5
    assert np.allclose(fx(signal, 48000)[:, -512:], .5 * signal[:, -512:], atol=1e-5)
    # Simulate host session persistence across distinct plugin instances.
    saved = fx.raw_state
    assert saved
    restored = load_plugin(str(bundle.resolve()))
    restored.raw_state = saved
    assert abs(restored.wet) < 1e-5 and abs(restored.input_gain) < 1e-5
    assert abs(restored.output_gain - .5) < 1e-5
    assert np.allclose(restored(signal, 48000)[:, -512:], .5 * signal[:, -512:], atol=1e-5)
    print(f"{bundle.name} passed stereo isolation, three controls and state recall.")


if __name__ == "__main__":
    path, = Path(sys.argv[1]).glob("*.vst3")
    clap, = path.parent.glob("*.clap")
    if sys.platform == "win32":
        import ctypes
        library, = path.rglob("*.vst3")
        ctypes.WinDLL(str(library.resolve())).GetPluginFactory
        ctypes.WinDLL(str(clap.resolve()))
        print("Testing the Windows VST3 module", library)
        assert library.relative_to(path).parts[:2] == ("Contents", "x86_64-win")
        path = library
    check(path)
