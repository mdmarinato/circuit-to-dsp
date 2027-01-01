# BMC094 Trimmed Balanced Outs: source boundary

The original [project page](https://www.bartonmusicalcircuits.com/trimbal/index.html)
and [build documentation](https://www.bartonmusicalcircuits.com/trimbal/documentation.pdf)
were retrieved from the registered Barton source. Their exact source hashes
are recorded in the CP709 receipt. The visible page 2 channel uses a 68 kΩ
input series resistor and 50 kΩ trim rheostat with the wiper bonded to its
ground end, a TL084 voltage follower (pins 2/3/1) and equal-10 kΩ inverter
(pins 13/12/14). Both output legs have a 100 Ω series resistor and parallel
10 µF nonpolarized and 10 nF coupling capacitors. The optional 10 kΩ trim
from the BOM is a separate documented configuration, not the nominal
50 kΩ. Four TL084 DIP packages are listed; eight channels are described
but only one is drawn. The power filter and bypass are described rather
than drawn in the channel schematic.

Two distinct PCB variants are described, 100 × 70 mm wirepad and
100 × 77 mm DB25. The DB25 is named as Tascam pinout but the native
numbered mapping is not provided in the source channel diagram. The
calibration text names BMC84 while the cover says BMC094. The ground-fill
remark is not continuity evidence. Neither fitted revision, all sixteen
amplifier units and associated numbered nets, actual board continuity,
nor calibrated output has been verified. Actual converter graph and
convert return 422; schematic review returns needs_review. No author
drawing or vendor data is redistributed.

Replay: `python scripts/check_bmc094_intake.py --directory /path/to/exact/source`.

CP710: the visible wiper-to-ground-end connection implements a rheostat,
not a conventional three-terminal divider after the 68 kΩ series
resistor. Actual ngspice nominal 50 kΩ and separately documented optional
10 kΩ configurations, six electrical fractions, three hypothetical source
resistances and three signed input voltages pass all 108 before-coupling
DC comparisons against independently calculated load currents/voltages.
Ideal finite amplifier gain is explicitly hypothetical. Worst voltage
error 6.36 µV, wrong conventional divider changes the half-trim node
by 0.279 V. This is internal DC only; the real outputs are capacitor
coupled, so it is not a claim of DC output, fitted trim tolerance, actual
TL084 behavior or calibration.

CP711: actual independently forced ideal positive/negative driver pairs
into each original 100 Ω resistor and parallel 10 µF/10 nF coupling
network (combined nominal 10.01 µF). Across three drive orientations,
four differential loads, three explicitly grounded side-load pairs and
eight frequencies, all 288 complex two-leg measurements agree with
independent two-node admittance equations; worst error 1.07e-14 V/V.
A series-capacitor substitution differs by 0.733 V/V.
The original BMC094 differs from BMC047's series capacitor arrangement
and internal ground reference. No shunt is silently added to the source:
all side loads are hypothetical receiver loads. Pure differential-only
DC return, actual capacitor ESR/leakage, connector mapping, phantom
tolerance and full installed channel remain unqualified.

CP712: the official [TI TL084 product page](https://www.ti.com/product/TL084)
links the actual TL084/TL084A/TL084B PSpice archive
[SLOJ071](https://www.ti.com/lit/zip/SLOJ071), one member TL084.301, and
[TL08xx datasheet](https://www.ti.com/lit/ds/symlink/tl084.pdf).
The exact ZIP, member and datasheet hashes are recorded without
redistributing those files. Datasheet p7 Table 4-5 confirms the visible
buffer and inverter pin roles; it does not supply the original missing
eight-channel native netlist. The 1989 family model is nominal ±15 V
and has single-section five-port ordering. Removing only the verified
terminal DOS EOF marker for transport, the original model fails a
1 kHz follower probe in the current local ngspice engine: POLY model
definition unavailable, circuit not parsed, output vector absent even
though API calls return zero. This is an engine-specific refusal, not
evidence that the vendor model or hardware is invalid. No silently
substituted TL074, TL084H or other grade.

CP713: as a distinct diagnostic, translate only the two exact linear
POLY statements in the pinned TL084 family model, using the existing
verified translation (no fitted constants or different op-amp model).
The visible single input/follower/inverter and original parallel coupling
legs are evaluated with explicit receiver side loads. Nominal ±15 V
and extrapolated ±12 V are separately recorded, two trim totals, three
electrical fractions, two source resistances, two differential loads,
three side-load combinations and ten frequencies. At the pre-existing
0.1 dB, 2° and 1 mV/V null limits, 1,248/1,440 cases and all 480 null
conditions pass. The 192 refusals are at 40 and 60 kHz (48 per frequency
per rail). The unmodified model POLY refusal, actual TL084 package,
all-eight-channel supply interaction and physical circuit qualification
remain unresolved.
The full 1,440-row receipt is retained losslessly as deterministic gzip,
with hash and row count in the compact JSON summary, to avoid oversized
connector transfers. The checker emits the original JSON bytes; compare
them against the uncompressed SHA-256 in the summary.

CP714: actual PWL positive/negative step sequence through the original
parallel capacitors and 100 Ω legs, with four differential loads and
three explicit receiver-side ground shunt pairs. An independent two-state
first-order-hold solution using the load conductance and modal time
constants checks 19,200 frames at 48 kHz (two leg observables) per case.
All 12 cases pass; worst error 2.482 nV, wrong series capacitor error
0.1261 V. Asymmetric receiver generates conditional common-mode peak
24.24 mV, unlike matched loads. Pure differential-only DC conductance
matrix is rank 1; no absolute output reference is inferred or silently
added. Original actual capacitor/driver/device/package and whole-module
behavior remain unqualified.

CP716: because the author's DB25 variant explicitly names Tascam pinout,
the exact [Tascam Studio Bridge specifications p2](https://cf.tascam.com/wp-content/uploads/downloads/products/tascam/studio_bridge/studio_bridge_e-spec_om_rev.pdf#page=2)
were reviewed as a candidate reference. The drawing provides 24 distinct
hot/cold/ground contacts across eight channels, and leaves pin 13 without
a signal label. The recorded literal table is independently checked for
missing/duplicate contacts, swapped polarity and unexpected pin 13
assignment. The reference does not prove the BMC094 board follows it:
native PCB pad/net mapping, connector orientation and physical continuity
are still unverified. No fabricated wiring or source promotion.

CP717: the independent BMC094 BOM page 3 annotation references the
same [PJ-323M candidate](https://www.taydaelectronics.com/pj-323m-3-5-mm-mono-phone-jack.html)
as the previously reviewed BMC103, quantity eight. Rechecked exact
[A-2557 vendor drawing](https://www.taydaelectronics.com/datasheets/files/A-2557.pdf)
and the prior numbered-role receipt: 3 sleeve, 4 tip, 5 normal with
closed pair 4/5. The visible channel symbol shows the input tip through
68 kΩ and its normal and sleeve tied to ground. That is separate
functional evidence, not a verified mapping of the author's unnumbered
symbol to the populated PCB or physical switching continuity.

CP719: original generic eight-independent-lane matched ideal FOH route,
with eight fixed electrical resistance fractions, distinct nominal 50 kΩ
and optional 10 kΩ configurations and explicit hypothetical 1 kΩ source,
2 kΩ differential and matched 100 kΩ receiver shunts. Actual Vult JS/native
compiled outputs compare against independent two-state CP714 equations
over 8,192 frames, 16 voltages, both profiles (262,144 scalar comparisons
per host). Worst native error 4.391 nV; exact antiphase, isolated single
lane, reset/repeat/partition checks. This is a generic ideal signal route,
not the fitted TL084 family response, all-channel supply interaction,
asymmetric receiver, native connector mapping or hardware qualification.

CP720: independent held-out, seeded non-musical multitone/step/sign
stimuli are applied simultaneously to the generic eight-lane Vult route.
Each of the sixteen (two trim totals by eight lanes) actual ngspice PWL
comparisons uses the ideal forced driver and original parallel coupling
network under the fixed matched receiver and hypothetical source
conditions. All sixteen cases pass, 153,600 scalar observations per
compiled host, worst native error 11.78 nV. The previous 192 translated
TL084 AC refusals are unaffected; this is not electrical equivalence
of the fitted chip, asymmetric load, board, DAW or complete module.
