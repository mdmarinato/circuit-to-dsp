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
