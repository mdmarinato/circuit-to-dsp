# Preregistered active discrete-time graph conservation

Base: d7dcf9d0f4d41b749f8fbf090f7254e32babd722.

Use the six unchanged authored active fixtures from the ordered
nonimpulse study, all 52 observations and the original 4096-sample
dyadic step/seeded noise input. Reuse the exact ordered scalar
sources, explicit equilibration and independent unreduced
trapezoidal MNA reference. Retain the original 52/52 JS and 49/52
native waveform decisions as a separate line of evidence.

Extend the [passive discrete conservation relation](mna-time-conservation-2026-12-30.md)
only in an explicit offline active mode. For each non-ground node,
reconstruct paired consecutive-sample branch currents: resistive
paired drop, capacitive twice-Fs difference, independent and
controlled voltage-branch paired currents. In addition to the
existing capacitor drops and VIN voltage, verify the instantaneous
finite VCVS output/control gain relation and ideal nullator input
voltage equality. Include the ideal constraint's oriented output
current in KCL. Propagate the same physical-unit observation
bounds and independent reference residual; do not change any
individual waveform or terminal gate.

Freeze four polarity/constraint controls per case: reverse the
measured VIN current, reverse the first capacitor drop, reverse the
first controlled voltage-branch current, and reverse the finite Eraw
output node or the ideal plus-input voltage observation. The last
control must fail its specific measured E/O constitutive relation.
Keep the independent full reference unchanged for all controls.

Record all relation and individual waveform flags separately.
Retain the compact witness identities and optionally the complete
52 x 3 x 4096 little-endian float64 traces (5,111,808 bytes)
for a later independently verified receipt. No new Studio, CLI
or product model; no relaxation of the original scalar output
qualification, and no hardware or DAW claim.
