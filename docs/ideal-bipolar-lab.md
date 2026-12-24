# Explicitly ideal bipolar RC lab profile

This offline proof has **one unloaded output, OUT relative to 0**,
and no external input. It is not a CircuitJS or SPICE import, not
a physical op-amp model, and not connected to Studio, general conversion,
plugin export, or listening. It writes no audio.

The profile is six typed records after the exact marker. This independently
authored example uses ohms, farads, and volts:

```text
c2d.ideal_bipolar_rc.v1
port output OUT 0 unloaded
amp ideal_comparator POS TIMING OUT 0 12.5
r_timing OUT TIMING 16000
c_timing TIMING 0 220e-9
r_feedback OUT POS 100000
r_ground POS 0 100000
```

Only that labeled topology is supported. The comparator is symmetric
(±12.5 V here), has zero output impedance, and does not load its inputs.
The trip point magnitude is `rail * beta`, where
`beta = r_ground / (r_feedback + r_ground)`. One half-period is
`r_timing * c_timing * log((1 + beta)/(1 - beta))`. C99 output samples
the square-wave rail state in volts at 44.1, 48, or 96 kHz. Reset starts
at the high-rail edge in steady state, not from the power-on transient.
There is no slew, output loading, overshoot, or antialiasing model.

For local code use, `read_ideal_bipolar(raw_bytes)` reports the source
digest, threshold, and frequency; `emit_ideal_bipolar_c(raw_bytes,
sample_rate=48000)` returns C99 source without writing any file.
Save the typed example above as `ideal-bipolar.txt`. For the local receipt,
C99 on stdout, and numerical regression:

```sh
python -m circuit2vult.ideal_bipolar ideal-bipolar.txt
python -m circuit2vult.ideal_bipolar ideal-bipolar.txt --emit-c --sample-rate 48000
PYTHONPATH=tests:. python -m unittest test_ideal_bipolar
```

A separately written ngspice circuit verifies thresholds, rails,
frequency and duty for both the baseline and a doubled timing resistor.
Compiled C checks numeric voltage, per-instance bounded phase, reset,
and sampled edge positions at three rates. The untouched external
[Falstad CircuitJS example](https://github.com/sharpie7/circuitjs1/blob/dd47cf43a1baa91e2d6ae0f5884ccf0f589989bf/src/com/lushprojects/circuitjs1/public/circuits/relaxosc.txt)
is a holdout refusal, not an example for this profile. No external file
or model code is included.
