# Diode drive: native export pilot

In Studio, choose **Convert circuit** and select the original
[antiparallel fixture](../fixtures/factory/antiparallel-drive.cir). Listen
to the same test signal dry or through the modeled drive. Save the paired
WAVs, native C99 and conversion record. The dry file maps PCM16 / 32767 to
volts; no makeup gain, normalization, resampling, or input audio upload
occurs. The existing built-in diode models still use the separate Vult
conversion path.

The new profile recognizes one resistor from IN to OUT and two opposite
diodes from OUT to ground sharing one static Shockley model.
It reads literal **IS** and **N** from that model card. Extra loads,
capacitors, junction parasitics, separate models, temperature directives,
and mismatched terminal orientations are outside this native profile.
It does not execute uploaded SPICE decks.

The raw `drive_transfer` solves the static current balance at nominal
27 °C within ±2 V of input. `drive_next` instead uses first-order
antiderivative antialiasing: it averages the transfer over the interval
from the previous input to the current one. This reduces some aliases at
the cost of high-frequency attenuation and a phase shift. It is neither
an alias-free nor a hardware/pedal model. Begin each mono stream with
`DriveState state = {0}`; use `drive_reset` when starting a new stream.
The CPU cost has not been qualified for embedded targets.

For a reproducible local check:

```sh
python -m circuit2vult.drive_factory fixtures/factory/antiparallel-drive.cir drive.c
cc -std=c99 -Wall -Wextra -Werror -c drive.c
python scripts/check_factory_drive.py
```

When linking your host, link `-lm`. The reference checks 801 DC points
against independent ngspice values and repeats the comparison with a
changed series resistor. It checks exact signs, passivity, a topology
rejection case, reduced alias-bin energy for two coherent tones at
44.1/48/96 kHz, and independently integrates the transfer to verify the
audio path. These checks qualify neither arbitrary distortion circuits
nor arbitrary source audio.
