# Idealized two-timer oscillator

[Factory qualification](factory-coverage.md)

Upload [the authored test circuit](../fixtures/factory/two-timer-oscillator.cir)
as a text circuit in the hosted Studio. It produces a fixed-pitch WAV,
portable C99 source, and a conversion record
with SHA-256 provenance. The preview does not replace the active circuit
or offer a keyboard, DAW plugin, or physical-device model.

The supported netlist uses literal passive values and two built-in
behavioral timer names. These are explicit Circuit2DSP primitives, not
external libraries to run or a standalone ngspice deck. Their pin order is:

```text
Xname vdd charge_cap discharge clock reset gnd C2D_ASTABLE
Xname vdd pulse_cap trigger out reset gnd C2D_ONESHOT
```

Both resets must be tied to the positive supply and both capacitor
returns to node 0. The clock output must be the sole one-shot trigger;
the three timing resistors and two capacitors must match the fixture's
connections. The designators and non-ground node names are not fixed.
The parser rejects extra devices, external directives and ambiguous
or incorrectly wired outputs. It does not run an uploaded deck or
recognize bare NE556 pin numbers, transistor models, photos, or PDFs.

The clock capacitor starts empty; after its first high-to-low clock edge
the one-shot accepts falling edges only while idle. The threshold law is
one third to two thirds of supply; the steady clock period is
`ln(2)*(RA + 2*RB)*CA`, and the ideal pulse width is `ln(3)*RP*CP`.
A coincident end-of-pulse is processed before a new trigger; decimal
timestamps in the exported logic API still have floating-point rounding.
The fixture produces roughly a 267.17 Hz clock, 5.493 ms one-shot and
133.58 Hz output because alternate triggers are ignored. Smaller RP can
accept every trigger. Near-DC and out-of-range settings are rejected.

The exported audio is a separate DC-free rendering of the settled pulse,
with a cosine-tapered harmonic cutoff below 18 kHz and digital startup
at the first trigger. It is not a literal square wave or proof of zero
aliasing. The WAV applies a 12 ms entry and exit fade. The generated C
also exposes the raw idealized gate for timing comparisons.

Run `python scripts/check_factory_timer_pair.py` for an independent
ngspice reference: the astable uses a real simulated RC network with
hysteretic switching, and separate RC transients measure the pulse width.
Measured clock edges and widths then provide an independent event
classification for comparison with compiled C. This is not a connected
vendor latch or physical bench measurement. The public description of
the [two-stage oscillator](https://www.jameco.com/Jameco/workshop/diy/atari-punk-console.html)
and [TI's NE556 timer principles](https://www.ti.com/lit/ds/symlink/ne556.pdf)
informed the idealization. The test circuit is original to this repository.
