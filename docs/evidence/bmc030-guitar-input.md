# BMC030 Guitar Input

- [Original author page](https://www.bartonmusicalcircuits.com/gtrin/index.html).
- [Original dated author PDF](https://www.bartonmusicalcircuits.com/gtrin/documentation.pdf), 2015-02-23; page 3 signal drawing, page 4 description, page 5 BOM.
- [Intake receipt](../../database/source-revision-audits/bmc030-intake-849.json) and [replay](../../scripts/check_bmc030_intake.py).

The original interface has two separate inputs (external instrument
and independent return) and five outputs: amplified audio, envelope,
gate, return and square. The drawn amplifier input and output are both
AC coupled, the return output has two series electrolytic capacitors
with negative terminals joined. The original description calls the
470 kΩ input series item a capacitor once, but the drawing, subsequent
prose and BOM identify it as a resistor; the physical fitted item is
unverified. The author identifies two 1.2 kΩ resistors for the ±12 V
version and 1.5 kΩ alternatives for ±15 V. The drawing explicitly omits
power connectors; it does not establish full power/bypass or numbered
jack connectivity. Original graph and conversion endpoints refuse the
image PDF (HTTP 422). No physical fidelity or complete DSP export is
claimed. Author sources are referenced through links and hashes, not
redistributed.
