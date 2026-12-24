# Sallen–Key low-pass with explicit gain

Open [the example](../fixtures/factory/sallen-key-gain.cir) as a text circuit
using the local Python app. Standalone Studio opened as a file does not verify
imported or edited ideal op-amp feedback; it leaves the active circuit intact.
The browser regression is `node scripts/check_standalone_feedback.cjs` (set
`C2DSP_BROWSER=firefox` to use installed Playwright Firefox). The existing
ideal feedback-network exporter handles the example;
this is not the unity-follower-specific profile. IN is an ideal voltage
input, OUT is the ideal amplifier output, and 0 is return. Leave input
headroom: DC gain is 1.6 V/V (about +4.08 dB), not normalized unity.

With 10 kΩ series resistors and 10 nF capacitors, K = 1 + Rf/Rg. The ideal
transfer is K / [1 + (3−K)·R·C·s + (R·C·s)²], for a 1591.55 Hz natural
frequency and Q ≈ 0.7143 at K = 1.6. At K = 3 it is undamped; above K = 3
this ideal network is unstable.

Run `python scripts/check_sallen_key_gain.py` with the project dependencies.
It compares compiled 48 kHz Vult and the formula at 64 bilinear-mapped
AC points between 20 Hz and 20 kHz against a separately written ngspice
deck (VCVS open-loop gain 10⁹). The changed feedback resistor affects DC
gain; the changed feedback capacitor alters the response without changing
DC gain. Both diverge from the nominal reference. The verifier also
requires refusal of the undamped and unstable examples.

The example does not model finite bandwidth, slew, rails, real input or
output loading, a particular device, or inferred KiCad models.

## Check a local plugin

After opening the exact example in local Studio, download its Vult file.
Run the Linux test with the [pinned DPF checkout](plugins.md), a C++ compiler,
the repo's Node dependencies, NumPy, and Pedalboard 0.9.26:

```sh
python scripts/check_sallen_key_gain_plugins.py /path/to/download.vult \
  --dpf /path/to/DPF --out /path/to/new-result-directory
```

The check requires the unedited Studio download, builds and exercises CLAP
and VST3 with a mono nonmusical reference signal, and confirms bypass at
44.1 and 96 kHz. At 48 kHz the reference is the formula above after the
bilinear transform. This is a native Linux test, not a commercial DAW
session, hardware measurement, or an endorsement of other host formats.
