# Exact ideal-feedback constraint in the experimental MNA assembler

[Roadmap](../roadmap.md) · [Controlled source MNA](experimental-mna-controlled-2026-12-30.md) · [Finite feedback export comparison](experimental-mna-feedback-export-2026-12-30.md)

Base: cc3a622755462dc409913021774be309dc4b7770.

An explicit experimental ideal amplifier constraint now imposes
V(+) = V(-) with zero input branch current and an additional output
current unknown. The output current is positive from OUT to ground.
Unlike the finite-gain controlled voltage source or the existing
finite-gain convenience helper, this is an exact linear constraint
with no inferred gain, bandwidth, saturation or supply rails. The
existing finite-gain model remains unchanged. Degenerate terminals
and inconsistent or singular constrained-state systems are refused.

The existing unity-gain Sallen-Key example provides an independent
reference. With R1, R2, C1 feedback and C2 grounded, the ideal
response is

    H(s) = 1 / (1 + s(R1+R2)C2 + s^2 R1 R2 C1 C2)

The intermediate voltage is H(s)(1+s R2 C2), the amplifier input
and output are H(s), and the oriented capacitor voltages are the
intermediate voltage minus output, and output minus ground.
All five analytic probes match the reduced MNA state realization.
The three node voltages also match the existing independent ngspice
AC high-gain E-source proxy (gain 1e9), not a claimed exact physical
op-amp. A swapped-capacitor control is detected.

The ideal inverting two-resistor circuit further checks exact
zero differential input voltage, the negative output voltage and
signed output current by a direct DC MNA solution. An inconsistent
ideal constraint tied to the independent voltage input cannot be
reduced into a supported storage realization.

The nominal Sallen-Key candidate passes the existing full numerical
product comparison and the compiled JS/C++ cross-check. Peak errors:

| Check | Result |
| --- | ---: |
| Candidate JS versus ordinary checked product JS (V) | 8.60e-12 |
| Candidate native versus candidate JS (V) | 1.12e-8 |
| Ordinary product native versus its JS (V) | 2.18e-8 |
| Candidate native versus ngspice (V/V) | 1.25e-7 |
| Ordinary product native versus ngspice (V/V) | 2.75e-7 |

Four focused tests pass, including the real checked product
comparison, native host, analytic and native internal checks, DC
constraint and degenerate controls. All 31 experimental tests pass.

    python -m unittest discover -s tests -p test_experimental_mna_ideal_feedback.py -v

This is a separate experimental MNA model. Neither existing CLI
audit nor candidate export scopes admit this ideal active topology
yet. The nominal ordinary product already passes the strict native
waveform limit; no replacement is justified by this case alone.
Next: varied ideal Sallen-Key qualification, including non-impulse
stimulus and constraint-specific failure controls, before deciding
whether an opt-in audit is appropriate. No real op-amp, hardware,
DAW or browser evidence is asserted.
