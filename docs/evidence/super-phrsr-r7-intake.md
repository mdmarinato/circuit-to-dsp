# Super Synthesis PHRSR revision 7: hardware and firmware intake

[Original author folder](https://github.com/supersynthesis/eurorack/tree/95bfdeef4712208439dd99124231f5c0bdf0751f/Production%20Modules/PHRSR),
by Chris McDowell. The author's two README files specify CC0. The
module is a hybrid sequencer rather than an audio effect; circuit
conversion does not establish its firmware-dependent behavior.

## Checkpoint 638

[Diagnostic](../../scripts/check_super_phrsr_intake.py) and
[receipt](../../database/source-revision-audits/super-phrsr-intake-638.json)
bind 17 original assets by SHA-256 and Git blob identity:
two READMEs, original schematic PDF and panel, native schematic
and both PCB files, BOM/placement and three manufacturing archives,
firmware README, selected application/pin/config sources and the
provided 2024 ELF. The selected firmware sources do not constitute
a complete build archive. The firmware binary was read as bytes
and its little-endian ARM ELF32 executable header checked, with
a malformed magic negative control. It was not executed or flashed.

Actual HTTP native DCH graph/convert refuse 415. The PDF's two
vector pages (2008/1332 vector objects) return needs_review,
with graph/convert 422. Source BOM lists STM32F334K8, but the
selected V4 project .ioc specifies STM32F334K4Tx. The provided
binary's filename has a 2024 label. These identifiers are preserved;
none proves installed part, memory target or source-to-binary equivalence.
The catalog distinguishes firmware source and binary identity.
No native netlist or complete/playable DSP is qualified.
