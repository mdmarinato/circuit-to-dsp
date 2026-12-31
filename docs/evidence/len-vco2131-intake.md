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

## Original same-revision DRC (checkpoint 509)

The [original DRC diagnostic](../../scripts/check_len_vco2131_drc.py)
uses a fresh temporary exact-source checkout and verifies all original
source bytes after CAD execution. KiCad exit 5 reports 125 general
violations: 108 library footprint warnings, 15 silk edge-clearance
warnings and two starved-thermal errors. It also reports 30
unconnected errors and 208 parity warnings: three duplicate footprint
warnings, ten extra footprints, 89 symbol-field mismatches and 106
net conflicts. Six original ignored checks remain unchanged. These
are unmodified original-board observations, not inferred faults in
a specific assembled board. The [receipt](../../database/source-revision-audits/len-vco2131-drc-509.json)
preserves all refusal gates; no copper certification or board repair.

## Literal signal and connector ledger (checkpoint 510)

The [topology review](../../scripts/check_len_vco2131_topology.py) binds
all 360 electrical contacts, including all 16 SSI2131 and all 14
SN74HCS74 pins. Explicit seams include the pitch current node,
PWM diode clamps, soft-sync capacitor, timing capacitor, hard-sync
grounded pin, flip-flop inverted feedback and triangle-derived clock,
separate output gain/offset networks and power/reference devices.
It retains the R29 display value 270 Ω versus the literal 470 Ω
manufacturer part code, installed value unknown. Four declared
connector comparisons give 7/4, 10/0, 8/3 and 5/5 matched/unused or
one-sided contacts; these are logical pin comparisons, not copper.
Seven altered critical contact controls were all refused.
[Contact ledger receipt](../../database/source-revision-audits/len-vco2131-topology-510.json).
No source repair or claimed oscillator model.
