"""Render a local VST3 with the optional Linux test host."""

from pathlib import Path
import sys

import numpy as np
from pedalboard import load_plugin


def verify(path):
    plugin = load_plugin(str(path.resolve()))
    stimulus = (0.18 * np.sin(2 * np.pi * 440 * np.arange(48000) / 48000)).astype("float32")
    rendered = plugin(stimulus, 48000)
    if rendered.shape != stimulus.shape or not np.isfinite(rendered).all():
        raise ValueError("Expected one second of finite mono output.")
    if not 0 < np.max(abs(rendered)) <= 1 or np.max(abs(rendered - stimulus)) < 1e-4:
        raise ValueError("The wet circuit must process the test tone.")
    plugin.wet = 0.0
    dry = plugin(stimulus, 48000)
    if np.max(abs(dry[-500:] - stimulus[-500:])) >= 1e-5:
        raise ValueError("Wet control failed to reach the dry signal.")
    plugin.wet = 1.0
    if not np.array_equal(plugin(stimulus, 44100), stimulus):
        raise ValueError("Non-48 kHz audio must pass through unchanged.")
    print(f"{plugin.name} passed VST3 rendering, mix and bypass checks.")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit("Supply a trusted VST3 bundle.")
    for bundle in sys.argv[1:]:
        verify(Path(bundle))
