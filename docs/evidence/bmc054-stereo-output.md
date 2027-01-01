# BMC054 Stereo Output

- [Original author page](https://www.bartonmusicalcircuits.com/stereoouts/index.html).
- [Original PDF](https://www.bartonmusicalcircuits.com/stereoouts/documentation.pdf), 2018-07-25.
- [Receipt](../../database/source-revision-audits/bmc054-intake-909.json) and [replay](../../scripts/check_bmc054_intake.py).

The stock design has four DC-coupled inputs, loaded level and dual
pan tracks, independent inverting left/right mix busses, DC mono
line outputs, and two AC-coupled headphone branches through 10 Ω
and two opposing-polarity 47 µF capacitors per branch. The source
also describes an eight-input two-board modification; it is not
the stock circuit. The original p2 drawing of HVOL/2 needs review:
the right mixer feed line appears to meet contact 2-3 near a GND
symbol, and contact 2-1 is a visible stub without a clear connection,
although the prose describes both gangs as divider controls. Do
not silently mirror the left branch or infer a physical short.
Actual right volume contact assignment, potentiometer orientation,
and board continuity are unqualified. Original PDF graph/convert
is refused (HTTP 422); the page review is accepted only for review.
No original art or recordings are redistributed.
