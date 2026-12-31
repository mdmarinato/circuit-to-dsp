# Checkpoints 99–198: consolidation candidate (2026-12-31)

Base: main at `20372cbbb918db9865b120a34c72daa1eb6012de` (PR 116).
This candidate comprises 100 new checkpoints, including the final
whole-source omissions ledger. The candidate is not a release.
Merge follows exact candidate verification and mandatory CI, not this
document's existence.

## Panorama

- Compared nominal and frequency-mapped analog reference results across
  internal rates, with real causal resampling, finite precision, resource
  and tail checks. Bounded native CLAP/VST3 experiments and refusal evidence
  remain separate from shipping DAW or physical qualification.
- Source-completeness gate now distinguishes reviewed native and authored
  ideal definitions, reduced references and partial source scopes. The
  mono catalog still has 22 entries: 11 verified source definitions (one
  external native graph, five authored native ideal and five authored
  text definitions) and 11 partial. None is physically certified.
- Nine registered source groups and 27 schematic test cases have explicit
  state. The two newly registered cases add whole-drawing 710A and the
  Buffered Multiple source graph; they are not inflated mono-model counts.
  The 710A joint reference shows ten simultaneously observed ports in a
  separate Studio page, not a fabricated mono conversion.
- Actual native schematic/PCB, DRC and hierarchy controls demonstrate
  missing child files, stale revisions and lost copper despite equal
  declared pad metadata. Original files and all unresolved source/model
  issues are preserved.
- Buffered Multiple: matched 124 declared schematic/PCB contact identities;
  the full signal approximation with translated TL074 single-amplifier
  macro reference passed restricted 4x host comparisons, but the original
  POLY execution is refused, source/load variants fail, and LED, power,
  connector and package behavior remain unqualified. The whole-source
  ledger accounts for every contact without implying full modeling.

## Branch reconciliation

Remote main was confirmed unchanged. The old feature/tools/performance/
night/preview and RC3 branches predate the integrated base, include legacy
divergent commits, and were audited in the first consolidation. Do not
blindly merge these old versions or resurrect retired validation workflows.
Preserve the branches (including owner work). The only current integration
candidate is the 100-checkpoint validation branch; the current repo
had no other open pull request when checked. Re-audit exact remote heads
before merge.

## Verification plan and next fronts

Run the complete local unit population on the exact candidate, and all
macro checks, browser/CI checks and package reproducibility. Report
skipped or unavailable checks, not inferred success. Prioritize source
completeness with real native+PCB inventory and a true independent device
model; LED/current/package and variable-load evidence remain explicit
blockers. Continue the qualified joint multiport path into real
plugin/DAW host state and physical measurements before asserting 1:1.
Keep version 0.10.1 unless an independently qualified release is needed.
