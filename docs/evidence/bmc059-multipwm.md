# BMC059 MultiPWM: original source boundary

Original [author project](https://www.bartonmusicalcircuits.com/multipwm/index.html)
and [documentation](https://www.bartonmusicalcircuits.com/multipwm/documentation.pdf)
are pinned in the [intake receipt](../../database/source-revision-audits/bmc059-intake-949.json)
and [replay](../../scripts/check_bmc059_intake.py). The six-page
original includes the schematic on page 3, BOM on page 4
and board drawings later. Graph and conversion refuse the
image PDF with HTTP 422. No author audio files were fetched.

The author uses seven TL074 sections as open-loop
comparators, two endpoint summing sections and three
output mixing sections. The outputs retain distinct groups
of 2, 4 and 7 comparators; original drawing feedback is
47 kΩ, while the BOM specifies a separate 62 kΩ alternative
at ±15 V. The six unmarked bypass capacitors are described
as 0.01 µF in the schematic prose but 0.1 µF in the BOM.
The endpoint ladder in the drawing connects before the
outer comparator feed resistors; the written description
can be read differently. Actual board connectivity, fitted
values, comparator switching and complete DSP remain
unqualified.

## Visible schematic inventory (CP950)

[Receipt](../../database/source-revision-audits/bmc059-visible-connectivity-950.json)
and [replay](../../scripts/check_bmc059_visible_connectivity.py)
retain 167 logical terminal incidences. All 38 fixed
resistors agree with BOM counts, as do two bulk and
six unmarked bypass capacitor symbols. The 12 TL074
section roles and six supply contacts are recorded;
repeated numbered section identifiers do not establish
physical package assignment. The manual voltage tracks
have opposite physical drawn end assignments (PWMHI 1
to the rail-feed resistor, PWMLO 3). The 3MX group is
comparators 0/6, 5MX is 0/2/4/6, 8MX all seven, ordered
top-to-bottom. The capacitor value discrepancy, MOTM
physical numbered contacts and board continuity remain
unresolved.

## Loaded threshold controls and visible ladder (CP951)

[Receipt](../../database/source-revision-audits/bmc059-threshold-controls-951.json)
and [replay](../../scripts/check_bmc059_threshold_controls.py)
retain the two 68 kΩ manual feeds, four 100 kΩ tracks,
the two inverting summing sections, six 100 kΩ ladder
resistors and two 1 kΩ outer comparator input feeds.
The electrical fraction is measured from each grounded
track end; it is not a physical knob angle. Five independent
fraction profiles, four signed CV pairs and two forced
filtered rail magnitudes give 40/40 finite ideal DC
comparisons, maximum 3.56e-15 V. Top-greater, bottom-greater
and equal thresholds all occur. The drawing places the
ladder endpoints at the amplifier outputs; comparator
inputs are imposed unloaded. Physical input loading,
threshold ambiguity, package identity and actual switching
remain unqualified.

## All imposed comparator output words (CP952)

[Receipt](../../database/source-revision-audits/bmc059-mix-states-952.json)
and [replay](../../scripts/check_bmc059_mix_states.py)
preserve 3MX, 5MX and 8MX group membership and their
200 kΩ, 470 kΩ and 750 kΩ input resistors respectively.
Both author-specified output feedback cases (47 kΩ
with nominal ±12 V, 62 kΩ at ±15 V) are tested with
distinct output loads and imposed ±10 V or ±12 V
comparator outputs. All 128 possible binary drive words
per case give 256/256 finite ideal DC comparisons at
100 nV, maximum 2.67e-15 V. The drives are imposed;
not every word is physically reachable with a single
input and monotone threshold ladder. TL074 saturation,
signal dynamics and load-dependent output remain
unqualified.

## Compiled Vult conditional output-group mix (CP953)

[Receipt](../../database/source-revision-audits/bmc059-mix-vult-953.json)
and [replay](../../scripts/check_bmc059_mix_vult.py)
compile the separate author feedback/load profiles to
actual Vult JavaScript and native C++. All 128 binary
drive words are repeated 16 times per profile. There
are 12,288 scalar comparisons per host against the
independent exact CP952 SPICE observations, 2/2 profiles
on each host. Worst JS deviation is 1.10e-11 V; native
float deviation is 0.514 µV against the existing 2 µV
limit. Replay is deterministic and the hosts refuse
out-of-scope states. This only qualifies mixing imposed
comparator outputs, not a claim of real comparator
transfer or complete waveshaper equivalence.

## Endpoint ladder and input-current sensitivity (CP954)

[Receipt](../../database/source-revision-audits/bmc059-threshold-loading-954.json)
and [replay](../../scripts/check_bmc059_threshold_loading.py)
retain the visible pre-feed ladder endpoints and separately
test a hypothetical reading with endpoints after the
two outer 1 kΩ feeds. Three forced endpoint pairs,
five independent signed current profiles and two
topologies give 30/30 comparisons between nodal equations
and SPICE, maximum 1.56e-15 V. The current profiles are
hypothetical sensitivities, not TL074 bias specifications;
they include zero, signed nA and imposed 1 µA cases.
The possibility of different loaded thresholds does not
establish the actual board topology or comparator input
current.

## Explicit ideal decision and tie refusal boundary (CP955)

[Receipt](../../database/source-revision-audits/bmc059-ideal-decisions-955.json)
and [replay](../../scripts/check_bmc059_ideal_decisions.py)
use threshold profiles from CP951 in top-greater,
bottom-greater and equal cases at both rail magnitudes.
The ideal decision compares the common input against
each threshold, and the resulting imposed word is
compared with CP952 independent mixer results and
fresh SPICE behavioral comparator cases. 60/60
non-tie cases agree (maximum 8.89e-16 V). Thirty
near-tie cases are explicitly refused at a numerical
100 nV guard rather than assigning a fabricated
output. This guard is not physical comparator offset,
hysteresis, rail saturation, recovery or bandwidth.

## Translated TL074 open-loop candidate static boundary (CP956)

[Receipt](../../database/source-revision-audits/bmc059-tl074-comparator-candidate-956.json)
and [replay](../../scripts/check_bmc059_tl074_comparator_candidate.py)
retain the pinned TI TL074-family candidate, translated
linear POLY statements and the three actual resistor
load-group combinations with virtual summing ports
imposed at zero. At two forced rail magnitudes, three
common-mode voltages and six signed differential
voltages, all 108 static output signs agree. None of
the 108 output levels reproduce the CP952 imposed
levels at the 10 mV comparison limit; the maximum
deviation is 1.478 V. This exposes the earlier forced
level assumption rather than qualifying it. The
original POLY engine, ±12 V extrapolation, actual
open-loop recovery, saturation, slew, shared package
and whole waveshaper remain unqualified.

## Two unresolved bypass populations (CP957)

[Receipt](../../database/source-revision-audits/bmc059-power-alternatives-957.json)
and [replay](../../scripts/check_bmc059_power_alternatives.py)
preserve the original 10 Ω and 10 µF rail filters and
three bypass capacitors per rail. The schematic prose
0.01 µF and BOM 0.1 µF alternatives produce 10.03 µF
and 10.30 µF ideal totals per rail. Both are measured
separately at two forced rail magnitudes, two independent
rail drives, three imposed rail load states and nine
frequencies, 216/216 comparisons (maximum 2.29e-16 V/V).
Installed bypass capacitance, actual power coupling
and dynamic package currents remain unqualified.

## Independent qualitative scope-photo holdout (CP969)

The original author documentation page 2 shows triangle
input and 3-, 5- and 8-level output scope photos. The
[receipt](../../database/source-revision-audits/bmc059-ramp-holdout-969.json)
and [replay](../../scripts/check_bmc059_ramp_holdout.py)
use those photos only as a qualitative holdout; no demo
sound, calibrated timing or voltage trace is reproduced.
An independently generated straight up/down ramp crosses
the imposed equally spaced thresholds in both orders.
Both Vult JavaScript and native mixers preserve 3/5/8
levels, crossing group sequence and the three equally
spaced interior 5MX intervals (256/256/256 samples
in the synthetic fixture), with 12,288 scalar
comparisons per host against CP952. Moving one center
selection to an adjacent comparator preserves five
levels but fails uniform interior spacing on both
hosts. This strengthens group routing evidence without
changing any previous equality, level or physical
comparator refusal.
