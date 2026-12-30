# Standalone dependency and Markdown selection guard

The [hosted boundary regression](markdown-spice-record-boundary-2026-12-30.md)
records explicit software evidence for an omitted dependency and diode
model. The standalone editor previously skipped file directives and
could reset the circuit before rejecting a custom diode card. Its
Markdown selection also dropped circuit-shaped records outside the
chosen block (for example a second load resistor). This could display
a bounded but different circuit.

The standalone guard refuses file-card prefixes without resolving or
echoing the filename, and checks a custom diode model before reset
or Markdown selection. The selected Markdown fence or explicit
wrapper refuses recognizable circuit records outside its boundaries
with the original line number; descriptive prose, full-line comments
and an unrelated code example remain usable. This is a boundary check
for the existing supported text grammar, not a general SPICE interpreter.

Two new production-function Node tests failed on the prior page.
All 22 Studio control-flow tests pass after the fix. Three additional
authored upload checks (missing model dependency, extra resistor outside
a Markdown fence, custom diode model) were also exercised at the real
hosted graph endpoint on both mounts. All six returned 422 with the
expected diagnostic, no dependency filename.

The browser regression now supports `--owned-only` alongside its
original pinned external input. The main Studio verification runs it
with 15 owned refusal cases, clean recovery and preserved previous
circuit on both HTTP mounts and the standalone page. The actual browser
test is a separate required CI check; the local Node tests and syntax
checks are not a substitute. No real browser run was possible in the
local environment at this checkpoint.
