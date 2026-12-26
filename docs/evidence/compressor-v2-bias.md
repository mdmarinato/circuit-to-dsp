# Compressor V2: scoped DC bias check

Musikding supplies the [dual-variant circuit drawing](https://www.musikding.de/docs/musikding/compross/compressorV2schalt.pdf), [Ross BOM](https://www.musikding.de/docs/musikding/compross/ross_BOM_de.pdf), and [operating values](https://www.musikding.de/docs/musikding/compross/CompressorValues_LM13700.pdf).
The drawing and operating-values PDF SHA-256 digests are respectively
`c9bbf4b548dfd608cac8effffd560e21b5a8c300c3c3c6612f5dd57082ee1bde`
and `bac78da1c0fe102f6aa721e448ba24157e4732e330683e68f0bfd4346eee9844`.
The operating values use an 8.95 V battery, no signal, and maximum sensitivity;
the preceding trimmer-setting instructions are a different condition.
The LM13700 pin 5 values are on the OTA **output** (Ross 3.2 V, Dyna 1.8 V),
not the amplifier bias-current input on pin 1.

`python -m scripts.check_compressor_v2_bias` evaluates only the nominal
R21/R22 divider and the resistive load to Q1's observed 1.9 V base, with the
coupling and decoupling capacitors open at DC. It compares a nodal equation
with an independently assembled linear ngspice fragment; it does not predict
Q1, use an OTA macromodel, or solve the feedback loop. The Ross path is two
470 kΩ resistors; the Dyna path is a jumper plus 1 MΩ.

| Variant | Nominal loaded Vb | Published Vb |
|---|---:|---:|
| Ross | 2.892217 V | 2.9 V |
| Dyna | 2.893350 V | 2.76 V |

The Ross value agrees at its printed precision. The Dyna nominal fragment
differs by 133.35 mV, equivalent to a further 7.45 µA sink at the reported
node voltage if the other nominal assumptions hold. This does not establish
an actual extra load: measured component values, tolerances and the exact
build are not known. Do not combine the two columns or fit a hidden branch
to force the Dyna match. The analytic and simulator results agreed within
1 nV for both variants; swapping the divider resistors shifted the result
by more than 3 V, a negative control for the connection order.

TI publishes an [LM13700 PSpice model](https://www.ti.com/product/LM13700#design-development),
`SNOM267`, checked here as declarations only: one nine-terminal OTA model
with physical pin numbers, not a dual-channel drop-in netlist. Model member
SHA-256: `666df501773da5e65f7fd3b3c806b2c1ae7770784685dd8191a9df33b382f390`.
The [datasheet](https://www.ti.com/lit/ds/symlink/lm13700.pdf) §6.2 lists a
9.5 V single-supply minimum, so the published pedal readings at 8.95 V are
outside that recommended range. They are not disproved by the range, and a
macro simulation there would be an extrapolation. A future test must first
verify the explicit pin mapping, build variant, supply, and OTA behavior
against a suitable bench before testing attack and release. Manufacturer
files are not redistributed. No full-pedal simulation, Studio export,
independent new hardware measurement or Gate 8 pass.
