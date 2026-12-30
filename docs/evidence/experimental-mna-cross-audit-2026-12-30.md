# Offline MNA cross-audit command for bounded R/C graphs

[Roadmap](../roadmap.md) · [Floating branch checkpoint](experimental-mna-floating-states-2026-12-30.md) · [Audit command](../../scripts/check_mna_reduction.py) · [Tests](../../tests/test_mna_reduction_audit.py)

Base: `9e28ee3c4c21a7e4851facfa43afbf6a84b38e6e`.

The previously authored experimental model is now available as a
separate opt-in **read-only** offline audit. The existing product
conversion and precision rules remain unchanged. The command accepts
a checked text R/C graph with one or two independent original
capacitors, at most 12 parts and 10 simple node names (including
IN, OUT, and ground).

From a configured repository checkout:

```bash
python -m scripts.check_mna_reduction examples/rc_high_pass.cir
```

The command verifies that the distinct existing CLI accepted the same
source bytes and normalized netlist, in a temporary private directory.
It then compiles the experimental MNA kernel for every internal/output
voltage and each oriented original capacitor voltage. It checks
complex responses at seven bilinear-mapped frequencies against the
ngspice node results, and compares the actual compiled product
output with the independent MNA output. JSON includes source and
compiled-kernel hashes, probe identities and signs, exact limits,
pass/fail, and no permanent export. Unsupported profiles, redundant
states, missing tools, unsettled impulses and unsuccessful existing
CLI exports never produce a successful audit.

The positive fixture is a two-capacitor floating high-pass ladder.
The fault-injection regression zeros the experimental compiled probes
while retaining the checked product; the audit must fail.
Unsupported diode, extra-capacitor, redundant-capacitor and open
graph controls are rejected before the existing conversion runs.
The command also independently checked the existing high-pass
example, with a 4.48e-10 V/V peak node/branch error against
ngspice and a 5.01e-13 V peak product/MNA waveform difference.

Run
`python -m unittest discover -s tests -p test_mna_reduction_audit.py -v`.
All three audit tests passed. This is a separate graph-implementation
audit, not a claim that a schematic was correctly recognized, a
physical unit was measured, a device model is complete, or a real
DAW/browser was exercised. No new Studio import profiles, product
dispatch, releases or deployment are enabled.

Next: qualify this audit over a frozen, stratified set of existing
supported passive networks, report exclusions honestly, and
evaluate whether an opt-in product CLI receipt can incorporate it
without weakening any existing comparison.
