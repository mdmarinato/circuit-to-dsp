# BMC082 Quad Triangle Frequency Doubler: original source boundary

Original [author project](https://www.bartonmusicalcircuits.com/4hp/freqdoubler/index.html)
and [documentation](https://www.bartonmusicalcircuits.com/4hp/freqdoubler/documentation.pdf)
have pinned identities in the [intake receipt](../../database/source-revision-audits/bmc082-intake-970.json)
and [replay](../../scripts/check_bmc082_intake.py). The
four-page document includes the full four-channel
schematic on page 3 and parts/board drawings on
pages 3–4. Graph and conversion refuse the image PDF
with HTTP 422; schematic review is not a complete
electrical graph.

The author describes four cascaded full-wave rectifiers
with three switching-jack normals, allowing separate
inputs or successive stages. Each input and output
has a 10 µF drawn coupling capacitor. The rail bypass
capacitors are 0.01 µF in drawing/prose and 0.1 µF
in the BOM. The diode BOM allows 1N4148 or another
switching diode; exact fitted parts are unknown. The
author describes PJ-323M jacks and explicitly states
that the traced board image omits ground connections.
No physical jack pin, package identity, diode dynamics,
installed capacitance or whole-circuit DSP is qualified.

## Visible four-channel inventory (CP971)

[Receipt](../../database/source-revision-audits/bmc082-visible-connectivity-971.json)
and [replay](../../scripts/check_bmc082_visible_connectivity.py)
record 158 visible logical incidences, all four channel
paths, eight diode symbol roles, eight opamp sections,
four supply contacts and eight jack symbols. All 26
fixed resistor and 14 capacitor counts match the BOM,
but the four bypass values disagree. Positive ends of
the drawn input and output coupling capacitors are
retained toward each rectifier stage; no actual DC
bias or installed capacitor direction is assumed.
The three input normals are separate from the five
explicitly unconnected normals. Repeated opamp section
numbers and jack symbol functions do not prove physical
package assignment or numbered jack pin mappings.

## Forced diode-state core polarity (CP972)

[Receipt](../../database/source-revision-audits/bmc082-rectifier-core-972.json)
and [replay](../../scripts/check_bmc082_rectifier_core.py)
impose the voltage after the input capacitor, with
separate conducting clamp/half-wave branches and
three imposed forward voltage drops. The source
resistor ratio predicts a negative full-wave core
output, −1.65 × absolute input voltage, before the
output capacitor. Ten signed drive levels and two
nominal rail magnitudes give 54/60 comparisons
at 100 nV/A against infinite ideal gain. Six −8 V
cases exceed the numerical limit (maximum
136.62 nV); six ±8 V cases on nominal ±12 V
necessarily exceed the supply magnitude. Both
refusals are retained separately. This is not
a physical diode or coupling-capacitor model.

## Finite-gain replay of original core refusals (CP973)

[Receipt](../../database/source-revision-audits/bmc082-finite-core-replay-973.json)
and [replay](../../scripts/check_bmc082_finite_core_replay.py)
solve the six independent nodal unknowns with the same
finite ideal gain of 10⁹ used in the CP972 SPICE
fixture. The separate finite solution matches all
60/60 original observations at the unchanged 100
nV/A limit, maximum 1.07e-14 in volts/amperes.
This explains the earlier ideal-infinite comparison
deviation without removing the six original numerical
refusals or six necessary rail refusals. It does
not establish a physical TL074 gain, diode state
or complete rectifier transfer.

## Output coupling and conditional drawn-polarity bias (CP974)

[Receipt](../../database/source-revision-audits/bmc082-output-coupling-974.json)
and [replay](../../scripts/check_bmc082_output_coupling.py)
use an imposed negative full-wave voltage at the
rectifier output and the visible 10 µF capacitor
and 1 kΩ series output resistor. Two synthetic
triangle amplitudes, two frequencies and two loads
give 8/8 finite-ramp cases of 9,600 frames at 48 kHz,
maximum 1.41e-9 V versus an independent analytic
first-order response. All eight show negative
tail mean voltage from the drawn positive capacitor
terminal to its negative terminal (minimum
−0.695 V across the test). This warns that the
source-polarity assumption needs actual DC bias
and installed component evidence; no assertion
about the real capacitor or hardware safety is made.

## Conditional four-channel cascade with all normal states (CP975)

[Receipt](../../database/source-revision-audits/bmc082-ideal-cascade-975.json)
and [replay](../../scripts/check_bmc082_ideal_cascade.py)
retain the four independent 10 µF input/output
couplings, two virtual input loads (100 kΩ and
200 kΩ), imposed ideal −1.65 absolute core transfer,
four output series resistors and distinct loads.
All eight possible normal-contact masks are imposed,
with independent synthetic inputs on disconnected
channels. An independent eight-state RK4 integration
and direct SPICE behavioral fixtures agree for 8/8
cases of 2,048 frames, four outputs each, maximum
12.22 nV at 20 µV limit. The next stage loads the
preceding output when normalled; it is not an
unloaded chain. This is a conditional ideal cascade,
not a model of actual diode transitions, physical
jack contacts, component bias or complete hardware.

## Bounded diode curve and translated candidate TL074 (CP976)

[Receipt](../../database/source-revision-audits/bmc082-candidate-diode-976.json)
and [replay](../../scripts/check_bmc082_candidate_diode.py)
use the previously pinned [onsemi typical 1N914/1N4148-family
forward graph](https://www.onsemi.com/download/data-sheet/pdf/1n914-d.pdf)
in its reviewed 1–100 µA interval. Each conducting
branch is imposed in a bounded affine segment and
compared with a finite ideal diode-segment solution,
using translated [TI TL074 candidate](https://www.ti.com/lit/zip/SLOJ068)
amplifier sections. Of 20 drive/rail cases, six lie
outside the reviewed graph, one further case has a
necessary rail refusal, and 9/13 remaining cases
meet the existing 1 mV/0.1 µA and segment checks.
Four selected-segment refusals are retained without
extrapolation. The actual diode orderable, physical
switching and native model engine remain unqualified.

## Adjacent diode segment recheck (CP977)

[Receipt](../../database/source-revision-audits/bmc082-adjacent-segment-977.json)
and [replay](../../scripts/check_bmc082_adjacent_segment.py)
re-solve only the four CP976 selected-segment failures
that fall in an immediately adjacent segment of the
same pinned typical graph. Four recover within the
unchanged segment, 1 mV and 0.1 µA criteria, compared
with the original ideal expected values (maximum
output error 72.08 µV). No new curve, extrapolation
or tolerance adjustment is used. The four original
single-segment refusals, six graph-domain refusals and
one necessary rail refusal are retained. The candidate
is still a static forced segment, not actual diode
switching or hardware.
