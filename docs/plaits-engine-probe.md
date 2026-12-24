# Plaits offline engine probe

This is a bounded source-level test of the upstream bass-drum DSP engine,
not full firmware emulation, a module clone, a plugin, or a hardware
measurement. The harness collects numeric summaries only. It writes no
WAV, records or plays no audio, and emits no rendered sample vectors.

## Upstream inputs

- [eurorack source at the pinned revision](https://github.com/pichenettes/eurorack/tree/f4cfa7697095a28d292bff758beb51deb49b5a86/plaits);
  [upstream license scope](https://github.com/pichenettes/eurorack/blob/f4cfa7697095a28d292bff758beb51deb49b5a86/README.md#license):
  STM32F code is MIT; hardware is CC BY-SA 3.0.
- The [engine source](https://github.com/pichenettes/eurorack/blob/f4cfa7697095a28d292bff758beb51deb49b5a86/plaits/dsp/engine/bass_drum_engine.cc)
  and compiled resources have their own MIT notices. The
  [desktop test source](https://github.com/pichenettes/eurorack/blob/f4cfa7697095a28d292bff758beb51deb49b5a86/plaits/test/plaits_test.cc)
  has a GPLv3-or-later notice; this independent harness neither copies nor compiles it.
- [stmlib at the upstream gitlink](https://github.com/pichenettes/stmlib/tree/e3bd7c9cc00e4364166f9905c0509b6ffd0535ec)
  is separately pinned. No upstream source, binary, CAD, audio, or third-party
  library is vendored by this bench.

Use a clean external checkout of the exact eurorack revision with its
`stmlib` submodule initialized at the gitlink; unrelated submodules are
not required. Run with Python 3 and a C++ compiler on Linux:

```sh
git clone https://github.com/pichenettes/eurorack.git /tmp/c2d-plaits-source
git -C /tmp/c2d-plaits-source checkout --detach f4cfa7697095a28d292bff758beb51deb49b5a86
git -C /tmp/c2d-plaits-source submodule update --init stmlib
python scripts/check_plaits_engine.py --upstream /tmp/c2d-plaits-source
```

The runner verifies both revisions and working trees, compiles unmodified
upstream engine code in a disposable directory with the upstream host
`TEST` path enabled, runs two fresh processes and prints one JSON summary.

## Fixture and boundaries

The engine's two explicit buffers are OUT (analog bass-drum path) and AUX
(synthetic bass-drum path). After eight low-trigger warmup blocks, the
probe supplies one rising edge over a 3,072-frame observation, in the
firmware's 12-frame blocks. Independent instances have zero-initialized
static storage, consistent with the firmware's static voice. The
fixture reseeds the shared upstream PRNG as each instance starts.

On Linux x86-64 with GNU C++ 14.2, OUT RMS/peak were 0.309625/0.593110
and AUX RMS/peak were 0.360368/0.779633, separation 0.389088 RMS. The
same seed repeats sample-for-sample inside the process; the JSON summaries
match between processes. A changed seed changes AUX only, an omitted edge
is silent, and interchanging OUT/AUX fails the directional RMS/peak gates.
The thresholds qualify this fixed test setup, not arbitrary patches.

The DSP constants specify a nominal 48 kHz; the upstream notes a hardware
clock correction. The host does not model trigger-voltage conditioning,
CV calibration, engine selection, the hardware sample clock, codec or
analog output loading. No DAW or speaker, DAC, or physical board has been
verified. Add firmware-level and board-level oracles before claiming
broader equivalence.
