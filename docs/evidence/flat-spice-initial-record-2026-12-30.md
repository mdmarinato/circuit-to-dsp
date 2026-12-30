# Attached initial-condition record boundary

The original [initial-state guard](passive-ac-spice-intake.md#generic-studio-intake-guard)
matched a whitespace-separated .ic card. An authored 1 kΩ / 1 µF
low-pass with zero input shows why that token boundary is insufficient.
Using fresh ngspice workers at 48 kHz, each of these cards establishes
1 V on OUT at the first sample and then decays with the 1 ms time
constant:

- `.ic v(out)=1` (canonical control)
- `.ic(v(out)=1)`
- `.ic,v(out)=1`
- `.IC)v(out)=1`
- `.ic"v(out)=1`

The first three measured values are approximately 1, 0.97938218,
0.95918946 V. All eight samples match the analytic exponential to
2e-6 V. The clean, commented-card and .nodeset controls remain at zero.
The four attached variants previously exported the same zero-state
circuit as the clean control; all ten HTTP projections returned success
for the comma form. This is a state-loss defect, not a missing solver
capability to emulate silently.

Match the ngspice record boundary before graph projection, including
punctuation, preserving the original line number; do not treat a full
line comment or an unrelated directive as an initial-state card.
Hosted Markdown must not silently discard circuit records outside its
selected block. The standalone Studio now also checks raw text before
extracting a Markdown block; the editor still refuses before resetting
the circuit. No conversion profile or initial-state support was added.

Reproduction:

```sh
python -m unittest tests.test_spice_initial_record
make studio-import-check
```

Before the fix the new Python checks failed in 22 subtests, including
all ten real HTTP routes, and both new Node guard checks failed. After
the fix 38 focused Python tests and all 16 Node control-flow tests
passed. The Node checks exercise the actual production editor and
standalone text intake functions, not a browser. The existing browser
runner now includes two attached forms; this run did not qualify a
real browser (Chromium binary unavailable), a physical RC circuit,
or audio behavior.
