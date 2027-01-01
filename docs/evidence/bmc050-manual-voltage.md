# BMC050 Manual Voltage: original source boundary

Original [author page](https://www.bartonmusicalcircuits.com/manvolt/index.html)
and [2017-06-11 documentation](https://www.bartonmusicalcircuits.com/manvolt/documentation.pdf)
have pinned identities in the [intake receipt](../../database/source-revision-audits/bmc050-intake-939.json)
and [replay](../../scripts/check_bmc050_intake.py). The four-page
document includes the schematic on page 2, BOM and board renderings.
Both graph and conversion remain HTTP 422; the schematic review
does not assign an exact graph.

The original visible drawing connects CD4066 pin 8 to the
first TL072 follower output **before** the 1 kΩ D output
resistor. The author's explanatory prose places the CD4066
tap **after** that resistor. Both are retained; the actual
PCB tap is not confirmed. The sample switch has visible pins
8/9 (signal), 6 (control); the trigger switch 4/3 (signal),
5 (control). Supply pins 14/7 are visible. The remaining
six switch contacts are unshown, not invented. The voltage
track, sample/track and slew controls, gate and trigger, and
four D/S/G/T outputs remain distinct. No physical switch,
threshold, regulator, timing or whole-circuit DSP is qualified.
