# 5F1 signal qualification: a DC deck is not an AC reference

Run `python scripts/check_codex_5f1_signal_negative.py /path/to/pinned/circuit-codex` locally with libngspice.
It reuses the pinned byte checks from the DC bench. The first control changes only the analysis command; the second also applies a unit perturbation in simulation to the existing ideal supply source. No device, transformer, rectifier or load parameters are added.

Both controls complete ten points from 20 Hz to 20 kHz. The first yields zero AC response. The second yields nonzero internal responses (for example, about 0.396 V/V at P1A) but still no loaded secondary output. That is supply coupling in the DC fixture, not amplifier gain. A successful simulator exit or a nonzero internal response is not a signal qualification.

The factory signal gate remains blocked. It needs a pinned revision with the complete signal path, a loaded transformer secondary and correct feedback reference, plus a matched independent signal dataset with source, load, control position and level. Overload additionally needs supported nonlinear and supply behavior or authoritative same-variant measurements. The modified measured build and Vintamped numerical comparison remain separately labeled in the [source bench](exploratory-source-bench.md).
