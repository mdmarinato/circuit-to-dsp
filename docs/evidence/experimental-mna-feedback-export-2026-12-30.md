# Independent MNA cross-check of the existing finite-op-amp export

[Roadmap](../roadmap.md) · [Two-state checkpoint](experimental-mna-two-state-2026-12-30.md) · [Finite amplifier CLI](../build.md#finite-op-amp-gain-and-bandwidth) · [Regression](../../tests/test_experimental_mna_feedback_export.py)

Base: `e50b6fa2e383eada83e583827d2e4f8096b04f6e`.

The prior experimental G/E models did not exercise a feedback loop
or the actual product export. This checkpoint adds two independently
authored negative-feedback circuits and checks the existing automatic
CLI's finite-amplifier export against the experimental two-state
MNA kernel, closed-form responses and an explicit ngspice deck.

Both fixtures use a 10 kΩ / 10 nF input RC network, finite voltage
gain 1000, 20 kHz gain-bandwidth product and a 10 kΩ load. The
reference implements the amplifier as an E source with a 20 Hz
open-loop RC pole and an ideal voltage buffer. One fixture is a
follower; the other has a 10 kΩ input and 22 kΩ feedback resistor
and therefore loads the upstream RC. The latter checks the summing
node as well as the RC node and the output.

For the follower, the independent closed-loop factor is
`1/(1+1/A0+s/(2*pi*GBW))`, multiplied by the input RC factor.
For the inverting stage let `A(s)=A0/(1+s*A0/(2*pi*GBW))`,
`r=1/(1+Rin/Rf*(1+A(s)))`. Independent KCL gives
`Vinv=r*Vfilt`, `Vout=-A(s)*Vinv` and
`Vfilt/Vin=1/(1+s*Rsource*C+Rsource/Rin*(1-r))`.
The stimulus is a unity 8,192-sample impulse at 48 kHz. Probe the
three complex voltages with ngspice at the bilinear-mapped analog
frequencies corresponding to 20, 100, 500, 1000, 4000, 12000 and
20000 Hz. The real checked CLI exports a Vult source and its own
validation receipt; compile that source and the distinct MNA source
with Vult 0.4.15 and execute both JavaScript kernels.

| Check | Maximum absolute discrepancy |
| --- | ---: |
| Follower compiled product vs compiled MNA waveform | 1.38e-13 V |
| Follower compiled product vs independent ngspice response | 5.22e-10 V/V |
| Inverting compiled product vs compiled MNA waveform | 6.65e-13 V |
| Inverting compiled product vs independent ngspice response | 3.73e-9 V/V |
| Deliberate 10× lower amplifier GBW | 0.340 V/V |
| Deliberately unloaded input of inverting stage | 0.499 V/V |

The positive-feedback mutation cannot generate an experimental kernel:
the reduced damping gate rejects it. The inverting fixture's
upstream-probe comparison makes missing loading visible. Both actual
CLI exports passed their existing validation, and all four new tests
and 19 experimental MNA tests passed. The compiler check exercises
Node-generated JavaScript, not a Chromium tab or live DAW.

Reproduce using
`python -m unittest discover -s tests -p test_experimental_mna_feedback_export.py -v`.
The scope is an independently checked existing linear profile,
not a new import capability or manufactured amplifier model. No
changes to automatic conversion, releases, deployment or device
claims were made. The next useful generalization is to qualify a
floating capacitor reduction with structurally independent branch
states, a singular/redundant negative control, and probe parity.
