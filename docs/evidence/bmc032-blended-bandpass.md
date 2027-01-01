# BMC032 Blended Bandpass

- [Original author project](https://www.bartonmusicalcircuits.com/bandpass/index.html).
- [Original dated PDF](https://www.bartonmusicalcircuits.com/bandpass/documentation.pdf), May 11, 2015, page 3 drawing and page 4 BOM.
- [Intake receipt](../../database/source-revision-audits/bmc032-intake-859.json) and [replay](../../scripts/check_bmc032_intake.py).

The original BMC32-labelled bandpass has two 0.02 µF integrators,
a dual-gang B100K frequency control with 470 Ω series resistors,
a B100K resonance control, A100K blend, and an SPDT inversion
switch. The blend output feedback resistor is 220 kΩ with 100 kΩ
input resistors, while the author describes an approximate gain
of two. The literal virtual-ground feedback ratio is 2.2;
loaded blend behavior requires a separate calculation. The
original drawing includes the supply filtering but does not
establish all actual fitted connector and PCB contacts. Graph
and conversion endpoints refuse the original image PDF (HTTP
422). No complete source graph, compiled DSP or physical
equivalence is certified; only original links, hashes and
factual review are stored.

## Visible logical terminal inventory (CP860)

[Receipt](../../database/source-revision-audits/bmc032-visible-connectivity-860.json)
and [replay](../../scripts/check_bmc032_visible_connectivity.py) retain
all visible resistor/capacitor values, dual-gang frequency controls,
resonance and blend terminal roles, six amplifier signal sections,
supply pin roles and the S1/S2/S3 drawing contacts. The visible
population agrees with the original BOM and gives 88 logical
component incidences excluding alternative connectors. Repeated
amplifier numbers do not establish which actual package has each
section. Unnumbered connector, switch and jack contacts are kept
unknown rather than invented. Replacing the drawn 220 kΩ feedback
with 200 kΩ or swapping inversion drawing contacts is explicitly
rejected.

## Conditional loaded blend and inversion (CP861)

[Receipt](../../database/source-revision-audits/bmc032-blend-dc-861.json)
and [replay](../../scripts/check_bmc032_blend_dc.py) force independent
dry and filter-output ports while retaining the shown inversion
stage, the grounded A100K wiper, both 100 kΩ source and summing
resistors, 220 kΩ feedback and output series/load. Two inversion
states, five electrical fractions, four drive combinations and
two loads yield 80/80 comparisons within 100 nV (maximum 5.83 nV).
The unloaded ideal summing-stage endpoint gain magnitude is
2.2/3, because the full pot segment is in parallel with the 100 kΩ
summing input; the author describes approximate half attenuation
and gain two. Equal same-sign inputs at midpoint produce 1.1
magnitude; inversion cancels at equal midpoint. Forcing 200 kΩ
instead of the drawn 220 kΩ yields 90.9 mV mutation error. The
actual switch, mechanical taper, filter response and physical
behavior remain unqualified.

## Conditional two-integrator core (CP862)

[Receipt](../../database/source-revision-audits/bmc032-core-ac-862.json)
and [replay](../../scripts/check_bmc032_core_ac.py) use the visible
10 kΩ differential connections, resonance path, two original
470 Ω plus ganged resistance integrator inputs and 20 nF feedback
capacitors. For the conditional virtual-ground model with equal
electrical gang positions, let `k = 1/(R C)` and `alpha,beta`
be the independently derived input and bandpass feedback factors.
The bandpass transfer is `-alpha*k*s/(s²+beta*k*s+k²)`; lowpass
is `-k/s` times bandpass. Twenty control pairs and nine
frequencies give 180/180 ngspice comparisons at 10 µV/V against
this ideal formula (maximum 0.319 µV/V). The modeled poles have
negative real part; this is not actual amplifier loop stability or
ganged control tracking. Driving the lowpass integrator from
the wrong node yields 0.163 V/V error.

## Conditional unequal electrical gang positions (CP863)

[Receipt](../../database/source-revision-audits/bmc032-dual-gang-863.json)
and [replay](../../scripts/check_bmc032_dual_gang.py) use six forced
unequal frequency-gang pairs, three resonance positions and eight
new bounded diagnostic frequencies. The ideal denominator becomes
`s² + beta*k_bp*s + k_bp*k_lp`, preserving separate time constants
rather than silently equating the two sections. All 144 ngspice
comparisons pass at 10 µV/V (maximum 0.756 µV/V), and the modeled
poles have negative real part. Incorrectly forcing both sections to
the same electrical fraction changes one holdout by 35.9 mV/V.
The selected unequal fractions are diagnostic, not a manufacturer
tolerance or measured tracking range; actual loop stability remains
unqualified.

## Conditional complete visible signal path (CP864)

[Receipt](../../database/source-revision-audits/bmc032-complete-signal-ac-864.json)
and [replay](../../scripts/check_bmc032_complete_signal_ac.py) join the
visible original input inverter, two-integrator core, optional
wet inversion, loaded grounded-wiper blend and output resistor
under a finite hypothetical opamp gain. Three frequency-gang
pairs, three resonance settings, two inversion states, three blend
positions, two imposed source/load pairs and eight frequencies
yield 864/864 nine-node comparisons at 10 µV/V (maximum 0.246 µV/V)
against separate ideal equations. The joined deck guards unique
component labels and the wet route in both switch positions.
Actual supply, fitted opamp behavior, native graph and complete
physical/DSP qualification remain distinct and unqualified.

## Conditional core transient (CP865)

[Receipt](../../database/source-revision-audits/bmc032-core-transient-865.json)
and [replay](../../scripts/check_bmc032_core_transient.py) integrate the
independent two-state ideal equations with an augmented
first-order-hold matrix exponential and compare actual ngspice
transients for three forced gang pairs, three resonance settings
and synthetic pulse/multitone inputs at 192 kHz. All 18 traces of
8,192 frames pass (147,456 four-node frames; max 1.36 µV under
20 µV guard); forcing the wrong integrator resistance changes
the mutation by 0.138 V. These are scoped ideal core transients,
not actual parts, analog loop stability, hardware or a compiled
plugin qualification.

## Compiled fixed conditional core (CP866)

[Receipt](../../database/source-revision-audits/bmc032-core-vult-866.json)
and [replay](../../scripts/check_bmc032_core_vult.py) generate fixed
FOH state updates from the independent two-state equations and
compile actual Vult-generated JavaScript and native C++ hosts.
All 18 synthetic pulse/multitone profiles of 8,192 frames pass each
host against the independent state-space trace; maximum JS error
10.5 pV and native error 1.18 µV at the 20 µV guard. JS partition
and reset replay and native repeated traces are exact; the native
host rejects an out-of-scope amplitude. Generated coefficients
and trace hashes identify these runs, not an asserted portable
bit-identical coefficient generation across every platform.
This is a fixed ideal core, not full circuit, a plugin callback
or hardware qualification.

## Compiled fixed joined signal path (CP867)

[Receipt](../../database/source-revision-audits/bmc032-full-vult-867.json)
and [replay](../../scripts/check_bmc032_full_vult.py) compile six
fixed conditional profiles of the joined visible input buffer,
two-state core, switch polarity, loaded blend and output. Both
Vult-generated JavaScript and native C++ and the actual ngspice
transient are compared against the independent ideal model
on synthetic pulse or multitone inputs. All six profiles of
8,192 frames pass the 20 µV guard (49,152 frames of four outputs
per host). Maximum native-vs-SPICE error 1.37 µV and
JS-vs-SPICE error 1.35 µV. Partition and repeated host checks
remain scoped to this fixed conditional representation;
there is no native complete graph, fitted-amplifier, plugin
real-time or physical qualification.
