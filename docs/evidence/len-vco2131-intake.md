# Len Popp SSI2131 Analog VCO original-source intake

- Source: [VCO-2131 at pinned revision df2c9bce](https://github.com/Len42/Synth/tree/df2c9bce0b41f2facde5b948054e239a5dcf9d07/modules/VCO-2131)
- Original licensing: CC BY 4.0 declared by the pinned module README.
  Original CAD, firmware, artwork and proprietary models are not
  redistributed by this diagnostic.
- The author's README explicitly warns that the older OSH Park middle
  board has a nonworking sub-oscillator; do not substitute that board
  for the pinned original or repair its connections by assumption.
  The README describes 10-octave tracking, while the calibration
  narrative reports the author's own 9-octave observation; neither
  is an independent measurement of this board.

Nine exact assets (root, Panel and Power sheets, PCB, project, BOM,
README, calibration notes and schematic PDF) matched the pinned
Git blob SHA-1 and SHA-256 inventory. The [intake script](../../scripts/check_len_vco2131_intake.py)
checks all bytes and exports a fresh, separate KiCad XML from the three
reachable schematic sheets. 111 literal components, 87 nets, and
360/360 declared electrical contacts are represented, with no
missing or undeclared contact keys. The strict native schematic and
PCB matching paths still refuse missing or duplicate declared unit
pins; literal coverage must not override these refusals. Anonymous
board pad inventory retains four NPTH and eleven plated holes with
no net declaration.

[Exact intake receipt](../../database/source-revision-audits/len-vco2131-intake-508.json).

Remaining: original DRC and board partition review, exact SSI2131 pin
roles and available physical model, calibration/temperature/cross-mode
evidence, deterministic output/control network diagnostics and actual
hardware validation. No source-certified, playable or physical 1:1
claim; the registered source remains blocked.
