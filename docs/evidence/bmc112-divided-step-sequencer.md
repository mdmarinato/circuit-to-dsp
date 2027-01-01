# BMC112 Divided Step Sequencer

Original [author page](https://www.bartonmusicalcircuits.com/divseq/index.html)
and [six-page documentation](https://www.bartonmusicalcircuits.com/divseq/documentation.pdf),
pinned in the [intake receipt](../../database/source-revision-audits/bmc112-intake-1031.json).
The drawing routes CD4024 count bits to four CD4051 switch chips
with eight shared step voltages. The author describes /1, /2,
/4 and /8 address rates. Fine-range prose is 2.6 V on p2 and
2.7 V on p3; the literal nominal unloaded track bank driven by
5 V through 10 kΩ is 2.77778 V. Preserve all three statements.
BMC113 is the author-described companion, not a physically
verified coupled system. Original raster graph/convert return HTTP 422.
Actual clock/reset timing, fitted switch transfer, regulator,
interboard/pin continuity and output loading remain unqualified.
No original audio or artwork redistributed.

### CP1032 — visible numbered signal roles

The p3 source routes all eight step wipers to the four
identical mux channel pin groups (13,14,15,12,1,5,2,4).
Their A/B/C controls (11/10/9) use sliding Q1–Q3,
Q2–Q4, Q3–Q5 and Q4–Q6 windows. Q7 is drawn unused.
The four buffer outputs and eight wipers, clock/reset, 5 V
and ground account for sixteen distinct visible inter-board
labels; label numbers 9 and 11 are not shown, not inferred
as physical open contacts. The crowded power drawing and
actual header row order remain separate unknowns.
[Receipt](../../database/source-revision-audits/bmc112-signal-roles-1032.json).

### CP1033 — manufacturer candidate settled semantics

Exact TI [CD4024B](https://www.ti.com/lit/ds/symlink/cd4024b.pdf)
page 1 and [CD4051B](https://www.ti.com/lit/ds/symlink/cd4051b.pdf)
tables 4-1 and 7-1 are pinned by hashes, not redistributed.
All 61 visible signal-pin roles correspond to the candidate
counter and four mux packages. The counter advances on a
negative clock transition and high RESET clears the bits;
the mux settled address is C:B:A and high INH disables all
channels. This supplies a candidate truth table, not fitted
part identity, ripple timing, simultaneous transitions or
analog switch behavior.
[Receipt](../../database/source-revision-audits/bmc112-cmos-candidates-1033.json).

### CP1034 — settled counter/address sequence

Starting with imposed CMOS reset/clock words, the source's
four bit windows are independently decoded and compared with
arithmetic floor/modulo addressing over an entire 7-bit
wrap and held/midcycle reset sequence. All 1,268 settled
address observations agree. The first 64 settled counts
cover all 64 ordered /1 and /8 address pairs, including
eight identical-address pairs. This is a settled truth-table
exercise, not propagation delay, pulse width or physical
simultaneous address stability.
[Receipt](../../database/source-revision-audits/bmc112-settled-counter-1034.json).

### CP1035 — paired synthetic settled-address holdout with BMC113

The author's BMC113 companion is exercised only with synthetic
held jack voltages: the first 64 settled /1 and /8 address pairs
select imposed levels 0.25, 0.75, …, 3.75 V. With two BMC113 loads,
all 128 arithmetic comparisons and 224 non-tie selector numerical
comparisons agree with independent SPICE. Sixteen equal-address
cases are kept separate from branch selection. The literal
ABS_DIF half-magnitude is preserved. LOW requires reverse diode
current for 30 non-tie pairs at 10 kΩ and none at 100 kΩ;
these are conditional functional refusals, not hardware failures.
No physical coupled output, source impedance, clock or reset
timing was measured.
[Receipt](../../database/source-revision-audits/bmc112-bmc113-paired-holdout-1035.json).

### CP1036 — shared-bank fine range under explicit wiper loading

With a forced ideal 5 V source and original eight 100 kΩ tracks,
the 10 kΩ fine feed yields 2.77778 V when all wipers are
unloaded. Across three electrical-fraction configurations,
four settled address sets (including all four channels on one
wiper), three imposed direct load conditions and both range
modes, all 72 independent SPICE cases agree at nine nodes.
The conditional lowest loaded fine-bank voltage is 2.27273 V.
The p2 2.6 V and p3 2.7 V statements remain distinct.
These imposed wiper loads are not actual multiplexer leakage
or buffer input impedance, and the regulator is not modeled.
[Receipt](../../database/source-revision-audits/bmc112-range-loading-1036.json).

### CP1037 — passive reset AC coupling

The original 10 nF reset capacitor and 100 kΩ return give
a nominal 1 ms time constant before external source resistance.
Independent PWL capacitor propagation matches all eight SPICE
cases (4096 samples at 48 kHz, worst 0.378 µV). The drawn
100 kΩ/1 kΩ threshold is 12/101 V, approximately the prose
0.12 V. The imposed 5 V long pulse releases to about −4.948 V
at the coupled comparator input; positive threshold occupancy
varies with drive and duration. These are passive voltages and
sample counts, not actual comparator overdrive, pulse output,
CMOS recognition or reset/clock timing.
[Receipt](../../database/source-revision-audits/bmc112-reset-coupling-1037.json).

### CP1039 — compiled settled address event model

Actual generated Vult JS and native C++ process the CP1034
reset/wrap input event sequences and return four settled
addresses. All 1,268 observations per host are exact and
the two host trace hashes match. Reset/partition replay
is identical for JS; native replay is identical and rejects
an imposed nonbinary input. The model concerns settled
counter events only, not analogue clock conditioning, ripple
propagation or switch transitions.
[Receipt](../../database/source-revision-audits/bmc112-settled-vult-1039.json).

### CP1040 — conditional candidate switch resistance and buffer

The pinned TI CD4051B table specifies 180/400 Ω typical/max
at 10 V and 125/240 Ω at 15 V at 25 °C. These values
are used as separate imposed fixed resistances, not interpolated
to the module's nominal 12 V supply. Across three imposed
wiper voltages, three buffer-input load conditions and two
output loads, all 72 independent SPICE comparisons agree.
The finite memoryless follower and 1 kΩ output series are
explicit; voltage dependence, actual Ron, charge injection,
buffer input current and measured switch timing remain unqualified.
[Receipt](../../database/source-revision-audits/bmc112-mux-loaded-buffer-1040.json).

### CP1041 — passive clock input and threshold

The original clock jack has a 100 kΩ pulldown and the
comparator reference uses 100 kΩ/1 kΩ. Under two forced
rails, seven input levels and three source resistances,
all 42 independent SPICE DC cases match the divider
equations (worst 8.89e-16 V). The ideal inverting
comparator decision depends on the actual passive input
margin rather than an assumed external voltage crossing.
No TL062 output level or propagation/CMOS timing is inferred.
[Receipt](../../database/source-revision-audits/bmc112-clock-threshold-1041.json).

### CP1042 — passive fine-feed capacitor response

The original fine feed's 10 kΩ and 10 nF are exercised
with a forced regulator-voltage pulse and the two explicitly
imposed equivalent track/load resistances (12.5 kΩ and
8.333 kΩ). The expected time constants are 55.56 µs
and 45.45 µs. Independent exact PWL propagation agrees
in all eight 2048-sample comparisons (192 kHz, worst
1.424 µV against 20 µV). No actual 78L05 transient,
mechanical range switch or mux timing was inferred.
[Receipt](../../database/source-revision-audits/bmc112-range-rc-1042.json).

### CP1043 — visual inter-board header numbering discrepancy

Both original p5 untraced board renderings show two eight-pad
rows labeled 1–8 and 9–16, in their respective drawing
orientations. The p3 schematic shows sixteen numbered signal
labels but omits 9 and 11 and includes 17 and 18.
Only 14 label identities are common; equal counts do not
prove equal pin mappings. Preserve this source discrepancy.
No remapping by numerical sequence or by an assumed board
orientation is authorized, and neither artwork is a verified
native netlist or measured inter-board continuity.
[Receipt](../../database/source-revision-audits/bmc112-header-artwork-1043.json).
