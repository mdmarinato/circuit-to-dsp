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
