# BMC049 Attenuverting Mixer rev 2 — original source intake (CP689)

Current original author [project page](https://www.bartonmusicalcircuits.com/atnmix/index.html)
and [documentation](https://www.bartonmusicalcircuits.com/atnmix/documentation.pdf)
matched both earlier archived SHA-256 values exactly. The revision date is
2023-04-17. Page 2 was visually inspected: five separately labelled input
cells (four TL074P sections and one TL072P section). Each visible cell has
B100K nominal potentiometer, equal 200K input/feedback and 100K bus feed.
One additional TL072P inverts the common bus with 100K feedback and a
1K series output resistor. The original page and wiring description support
five/ten channels; older prose in the same PDF describes four/eight and
an additional post-summing inversion not visibly present in the schematic.
Do not resolve this conflict by guessing missing stages or knob wiring.

The exact PDF returns graph/convert 422 and schematic review page 2
needs_review. The receipt records the visible pin roles, not numbered
manufacturing connectivity. Actual knob direction, dual-board population,
parts installed, electrical response and physical fidelity are unknown.
No author PDF or derivative drawing is redistributed.

CP690: one visible cell was independently tested with actual ngspice and
a hypothetical finite-gain ideal amplifier (10^6, no device model).
45/45 DC conditions: electrical fractions 0, .25, .5, .75, 1, three
hypothetical source resistances 0/1k/10k and three forced voltages.
The independent ideal input terminal is
Vsrc/[1+Rs(1/100k+(1-f)/200k)], wiper f*Vterm, cell (2f-1)*Vterm,
and forced virtual-bus current Vcell/100k. Worst difference 10.002 µV;
mutating 200k feedback to 100k causes 2.463 V error. Electrical fraction
is not physical knob rotation; virtual-ground bus and actual device
remain unqualified.

CP691: actual ngspice five-cell ideal visible mixer, including each
input separately, independent mixed signs, and five simultaneous 5 V
inputs. For the visually supported single post-cell inversion the
ideal output is -sum(cell_i) times the explicit load divider.
158/168 numeric conditions meet 100 µV; all 152 within a separately
declared hypothetical 10 V absolute internal guard also pass. Sixteen
outside-guard conditions stay refused, including ten finite-gain
numerical misses (up to 200.004 µV). The extra unseen inversion
described in legacy prose is detected by a 1.980 V output difference.
No saturation model, physical polarity, panel direction or MX expansion
is certified.

CP692: actual independent ngspice sweeps use exact previously pinned
manufacturer TL074/TL072 family models (local, not redistributed),
translated for the mixed-device visible five-cell topology. Four
electrical fraction sets, both ±12/±15 V ideal rail magnitudes, two
loads, six independent excitation vectors, hypothetical 1k source
resistance and seven frequencies. At 0.1 dB / 2° and 1 mV/V null
limits, 468/672 complete cases pass; 4,248/4,704 individual observations
pass and 2,968/2,968 null observations pass. The 204 complete-case
refusals are at 20, 40 and 60 kHz (68 each). No fitted-grade, actual
supply-network or full-module claim follows.

CP693: actual mixed-family ngspice DC stress across the same conditional
single-board topology, two rails, two loads, four electrical fractions
and five signed/zero/simultaneous input vectors. The conservative 10 V
internal ideal guard and 20 mV comparison threshold both pass in 64/80.
Those 64's worst candidate/ideal difference is 0.751 mV; all 16
outside-guard cases refuse numerically as well, with a worst 14.276 V
difference. This demonstrates candidate-model limiting rather than a
physical saturation measurement. No guard is relaxed.

CP694: the original rev2 cover points to the author's [rev1 PDF](https://bartonmusicalcircuits.com/atnmix/documentation1.pdf).
The linked 2023-01-17 revision was obtained over HTTPS from the same
official path and pinned (SHA-256
d04ab72ab116a4d3704ebbef96f3ce8e4e00cf753da9d65a418d0b192f392ac6).
The cover explicitly acknowledges a surplus output inverter and depicts
crossed-out resistor population with a 1k output change. Rev1 schematic
page 2 visibly shows four cells and two post-cell inversions as drawn;
rev2 visibly shows five cells and one. This directly corroborates the
documentary reason for the legacy prose, without assuming any particular
physical PCB rework or knob orientation. The rev1 PDF also refuses
graph/convert 422 and page 2 review needs_review. Keep the earlier
conflict and actual boards unqualified; do not count rev1 as an extra
successful circuit. No PDF/image redistribution.

CP695: independent original generic ideal transfer, with five input
voltages limited to ±0.1 V, five separate electrical fractions and six
observations (five cell voltages plus one loaded inverted mix).
Hypothetical 1k source resistance and 100k load fixed. Actual Vult JS
and C++ compilation and host execution against the independent DC
oracle: 1,054 frames, 6,324 scalar comparisons per host, exact isolated
cell zeroes, repeats and JS partition equality; worst C++ error
28.78 nV. This is deliberately not the real mixed-family frequency
transfer, actual panel, expansion, DAW or complete BMC049. All earlier
refusals stand.

CP696: separately seeded 160 held-out conditions with independent
electrical fraction grids, signed input voltages, all-centered controls
and all-zero stimuli. Actual ngspice finite-gain ideal decks and compiled
Vult JS/native observed six outputs per condition, 960 comparisons per
host. Both pass the 5 µV gate, worst JS 1.471 µV and native 1.484 µV;
the residual includes the finite-gain ideal simulator, not device
fitting. The exact independent fixture and earlier source receipt
identities are preserved. No complete circuit or physical equivalence.

CP697: all eight source/numerical receipts are linked in the observed_review
record, including the historical rev1 PDF explicitly distinguished from rev2.
The catalog remains 53 cases, with no new known_profile and no playable
or physical promotion. The explicit 204 AC and 16 DC refusals remain
visible. Next gates require exact fitted revision, native connectivity,
measured panel orientation and expansion and actual device response.

CP704: the exact rev2 documentation p4 explicitly supports connecting the two
MX wirepads, omitting only one marked mix section, and taking the loaded output
from the other board. The p2 fifth attenuverter is the second TL072 half
(6/5/7), so the conditional donor includes all five cells; it does not remove
the whole TL072 package. No OUT-to-OUT connection is used. A finite-gain ideal
ngspice diagnostic independently checks ten nominal cells, one retained
summer, output loading and MX current against analytic grouped equations.
216/224 cases meet the original 100 µV voltage limit, 1 nA MX-current
limit and conservative hypothetical 10 V guard. Eight all-5 V, endpoint-control
cases refuse both numerical and magnitude gates (no limit changes).
Open MX and missing donor-five feed each introduce 0.9803 V output error;
a second feedback path introduces 0.4902 V. This is a conditional
documented expansion topology, not fitted board population, current handling,
actual rail behavior, knob direction, or physical qualification. Earlier
single-board AC/DC refusals remain intact. Replay:
`python scripts/check_bmc049_mx_expansion.py --directory /path/to/exact/rev2`.

CP705: original generic ten-cell static Vult route reuses the nominal
attenuverter function with ten independent electrical fractions and signals
bounded to ±0.1 V, fixed hypothetical 1 kΩ source resistance and 100 kΩ
load. Twelve observations are ten cell voltages, loaded single-inversion
mix voltage and donor MX current. Actual compiled JS and native C++
compared to the separate CP704 equations over 1,067 input frames
(12,804 scalar observations per host): worst native voltage 41.92 nV
and current 0.288 pA, both within unchanged 2 µV/0.1 nA limits.
Exact basis isolation, cross-board opposite-sign cancellation, centered
signals, silence, partition and repeat checks pass. The route is an
original scoped static numerical reference, not a device model, tested
hardware expansion, DAW or whole original circuit. The 8 CP704 overload
refusals and earlier single-board refusals remain unchanged.

CP707: independent, separately seeded 140 held-out finite-gain ngspice
conditions, including quantized electrical fractions, signed discrete
stimuli, opposite-sign cross-board pairs, donor-only conditions, center
and silence. Actual JS and native compiled hosts compare 1,680 scalars
each, passing all 140 cases at 5 µV and 0.1 nA limits. Worst native
voltage error 4.812 µV and MX current error 22.71 pA include the
finite-gain ideal simulator and floating-point implementation; they
are not physical device fitting. No actual expansion, DAW or whole
circuit qualification follows. Existing overload and frequency refusals
remain unchanged.
