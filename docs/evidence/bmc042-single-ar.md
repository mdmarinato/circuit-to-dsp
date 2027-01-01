# BMC042 Single AR

- [Original author project](https://www.bartonmusicalcircuits.com/simplear/index.html).
- [Original dated PDF](https://www.bartonmusicalcircuits.com/simplear/documentation.pdf), 2016-03-07, page 3 schematic and BOM.
- [Pinned intake](../../database/source-revision-audits/bmc042-intake-869.json) and [replay](../../scripts/check_bmc042_intake.py).

The original PIC12F683P pin 5 provides PWM through 33 kΩ and
0.1 µF into a TL072 buffer; pins 6/7 read the decay/attack controls,
pins 2/3 select Loop/Time and pin 4 receives the conditioned input.
The author describes a nominal 2.5 V input threshold, 0–5 V output
and 16× slower time control. The original project page and PDF
contain no firmware source or binary in the registered assets:
PWM frequency, duty sequence and actual state-machine timing are
not reconstructed. The visible drawing has five 0.01 µF
capacitors while the BOM lists three; the installed values remain
unverified. The image PDF graph and conversion refuse (HTTP
422). Physical pin continuity, firmware execution and complete
DSP are unqualified. Only original links and factual review are
stored, not the author PDF or media.
