# BMC106 Resonant Glide: original source boundary

Original [author project](https://www.bartonmusicalcircuits.com/resglide/index.html)
and [2023-11-17 documentation](https://www.bartonmusicalcircuits.com/resglide/documentation.pdf)
are pinned in the [intake receipt](../../database/source-revision-audits/bmc106-intake-979.json)
and [replay](../../scripts/check_bmc106_intake.py).
The six-page original includes both channels of the
source schematic on page 3, BOM on page 4, board on
page 5 and explicitly untested alternatives on page 6.
Graph and conversion refuse the image PDF with HTTP
422.

The two independent low-frequency filter channels
each use three unity buffers and a gain-two
resonance amplifier. The A500K dual track slew pot
sets two distinct series resistances (each with
1 kΩ minimum); both 1 µF capacitors and the
33 kΩ resonance ground leg are visible. Both A100K
resonance controls are drawn; the author suggests
B100K as an alternative, not an installed identity.
Actual dual-gang tracking, TL064 orderable, jack
switch wiring and LED behavior remain unresolved.
The author's observation of oscillation does not
certify the exact marginal stability or physical
saturation dynamics.
