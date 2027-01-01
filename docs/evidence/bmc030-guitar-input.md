# BMC030 Guitar Input

- [Original author page](https://www.bartonmusicalcircuits.com/gtrin/index.html).
- [Original dated author PDF](https://www.bartonmusicalcircuits.com/gtrin/documentation.pdf), 2015-02-23; page 3 signal drawing, page 4 description, page 5 BOM.
- [Intake receipt](../../database/source-revision-audits/bmc030-intake-849.json) and [replay](../../scripts/check_bmc030_intake.py).

The original interface has two separate inputs (external instrument
and independent return) and five outputs: amplified audio, envelope,
gate, return and square. The drawn amplifier input and output are both
AC coupled, the return output has two series electrolytic capacitors
with negative terminals joined. The original description calls the
470 kΩ input series item a capacitor once, but the drawing, subsequent
prose and BOM identify it as a resistor; the physical fitted item is
unverified. The author identifies two 1.2 kΩ resistors for the ±12 V
version and 1.5 kΩ alternatives for ±15 V. The drawing explicitly omits
power connectors; it does not establish full power/bypass or numbered
jack connectivity. Original graph and conversion endpoints refuse the
image PDF (HTTP 422). No physical fidelity or complete DSP export is
claimed. Author sources are referenced through links and hashes, not
redistributed.

## Visible signal terminal inventory (CP850)

[Receipt](../../database/source-revision-audits/bmc030-visible-connectivity-850.json)
and [replay](../../scripts/check_bmc030_visible_connectivity.py) retain
76 visible component terminal incidences across the two named IC
packages' signal sections, resistors, capacitors, diode polarities
and controls. Gain-pot terminal 3 is visibly disconnected, and the
two return electrolytics have their negative terminals joined.
The original BOM contains two 10 Ω resistors, four 0.1 µF and two
10 µF capacitors not in the signal drawing; their power/bypass
wiring is not reconstructed. The numbered power and actual jack
contacts remain unqualified. A missing component and an invented
gain-pot contact are refused by the source review guard.

## Conditional preamp AC and gain switch (CP851)

[Receipt](../../database/source-revision-audits/bmc030-preamp-ac-851.json)
and [replay](../../scripts/check_bmc030_preamp_ac.py) evaluate the
drawn resistor version of the 470 kΩ input element separately from
the original wording discrepancy. The 0.1 µF coupling stages,
gain switch, gain rheostat, audio buffer and output load are
included. Two switch states, five electrical fractions, three
source resistances, two loads and eight frequencies yield 480/480
finite-gain small-signal comparisons at 1 µV/V (maximum 0.307 nV/V).
Leaving the drawn bypass open when commanded closed produces
8.15 V/V error. This is normalized conditional small-signal
analysis, not a claim that high gain can swing a one-volt physical
input within the supply rails or that the mechanical taper is known.

## Conditional independent return AC (CP852)

[Receipt](../../database/source-revision-audits/bmc030-return-ac-852.json)
and [replay](../../scripts/check_bmc030_return_ac.py) exercise the
independent source input, A100K control's electrical fraction,
finite-gain buffer and original two opposed 10 µF electrolytics.
The independent ideal series result is 5 µF. Five electrical
fractions, three source impedances, three imposed loads and eight
frequencies yield 360/360 small-signal comparisons; all four node
voltages match to below 100 nV/V. Shorting one capacitor produces
0.328 V/V error. This does not establish the floating midpoint's
actual DC bias, leakage, polarity stress or fitted amplifier and
capacitance.

## Square and gate DC threshold dividers (CP853)

[Receipt](../../database/source-revision-audits/bmc030-thresholds-853.json)
and [replay](../../scripts/check_bmc030_thresholds.py) compare the
drawn 100 kΩ/1 kΩ square threshold divider and 100 kΩ-fed gate
pot against independent loaded divider equations. Forced 12 V
and 15 V supplies, seven gate electrical fractions and three
explicit hypothetical comparator input loads yield 42/42
operating points at 10 nV. The exact unloaded square threshold
is rail/101 (118.812 mV or 148.515 mV), versus the author's
approximate rail/100 wording. The unloaded gate endpoint is
rail/2; actual comparator current, threshold offset, switching
and physical rail voltages remain unqualified.

## Conditional comparator output dividers (CP854)

[Receipt](../../database/source-revision-audits/bmc030-output-dividers-854.json)
and [replay](../../scripts/check_bmc030_output_dividers.py) keep the
author's 1.2 kΩ (12 V) and 1.5 kΩ (15 V) series-resistor alternatives
distinct. Forced comparator saturation levels and hypothetical
gate-diode drops produce 72/72 loaded divider comparisons at 10 nV.
With an explicitly forced rail-to-rail voltage, the unloaded square
peaks are 5.455 V and 6.000 V, not exactly the author's nominal 5 V;
the actual amplifier swing is unknown. Omitting the author 15 V
resistor change yields 0.805 V error in the mutation. The diode's
forward drop and off-state are imposed, and actual LED loading,
comparator saturation, switching and measured outputs are not
qualified.

## Conditional envelope release transient (CP855)

[Receipt](../../database/source-revision-audits/bmc030-envelope-release-855.json)
and [replay](../../scripts/check_bmc030_envelope_release.py) isolate the
10 µF envelope capacitor, original 100 Ω series minimum and 500 kΩ
electrical rheostat range, imposing the input diode open. The ideal
release time constant spans 1 ms to 5.001 s. Five electrical fractions,
three initialized voltages and two output loads yield 30/30
4,096-frame transient comparisons (122,880 observations per node;
maximum 17.1 nV). Sampling intervals follow each time constant
for diagnostic coverage, not a real-time audio rate. A wrong 10 Ω
minimum produces 0.697 V error. Detector charging, actual diode
leakage, capacitor tolerance and amplifier behavior are not
qualified.

## Bounded typical envelope-diode DC load line (CP856)

[Receipt](../../database/source-revision-audits/bmc030-envelope-diode-856.json)
and [replay](../../scripts/check_bmc030_envelope_diode.py) reuse the
previously reviewed [onsemi family typical graph](https://www.onsemi.com/download/data-sheet/pdf/1n914-d.pdf)
and exact data-sheet hash. With explicitly forced audio buffer
voltages and two hypothetical source impedances, the visible diode
and adjustable envelope release resistor yield 22/22 unique
in-domain load-line matches at 10 nV and 1 pA. The other 38 inputs
have no unique valid graph segment and are refused rather than
extrapolated. The BMC030 BOM allows generic 1N4148 or other small
signal switching diodes; this conditional candidate is not fitted
part identification, capacitor charging, reverse leakage, actual
amplifier output impedance or physical equivalence.

## High-gain necessary rail envelope (CP857)

[Receipt](../../database/source-revision-audits/bmc030-preamp-bounds-857.json)
and [replay](../../scripts/check_bmc030_preamp_bounds.py) exercise
new switch, electrical gain, source resistance, input-amplitude and
frequency combinations using the conditional finite-gain preamp.
For the two author supply variants, 192 eligible diagnostic
observations pass at 1 µV, while 96 input/amplification combinations
are refused because an ideal internal voltage reaches or exceeds
the forced rail. The linear diagnostic is not a physical clipping
model; the necessary rail bound alone cannot establish actual
TL074 output headroom or distortion. No refused point is counted
as a physical or DSP approval.
