# Checkpoints 1099–1198

Base main `dd6bc17d7172dc465075f0fcd39596c72f376836`. Work resumed from
`abd5bc34165fafa92499496e7df0f91daf2232c6` on the same validation branch.
This cycle records measurements, unresolved conflicts and the 0.11.0
candidate. A registered case alone grants no export permission.

| Source | Verified scope | Still open |
| --- | --- | --- |
| BMC117 | Conditional pitch filters, comparator and candidate ADC conditions | Cover identity, actual firmware, clock and board ground |
| BMC069 and BMC070 | Gate edges, loaded CV and timing boundaries | Comparator saturation, threshold disagreement and censored timing |
| BMC071 and BMC072 | Joint logic possibilities and pin alternatives | Capacitor populations, analog receiver levels and propagation |
| [BMC077](bmc077-parallel-dac.md) | 64 codes, 1,536 loaded DC checks and two Vult hosts | Six trim refusals, single-float misses, assembled values and skew |
| [BMC076](bmc076-common-input.md) | Correlated CIN, 486 masks per host, 789 DC probes | Conflicting threshold, spare resistor, jack contacts and drive |
| [BMC074](../../database/source-revision-audits/bmc074-supply-1194.json) | Passive coupling on both rail options | Loaded headroom, current and physical wiring |

## Replay

Use the [build environment](../build.md), including KiCad 10 and a real
Chromium. Keep the optional symbolic environment separate from deployment.
Run these commands from the checkout. The focused tests exercise the
reviewed records and broken controls. The individual evidence pages
describe regeneration with external originals.

```sh
python -m unittest discover -s tests -p 'test_bmc07*.py'
python .github/check-references.py
python scripts/check_source_catalog_static.py
make -j3 --keep-going verify
```

Check the [CI configuration](../../.github/workflows/check.yml) for the
pinned DPF revision and host checks. Require a green integration commit
before tagging. Keep deployment separate from [packaging](../../.github/workflows/release.yml).
The next electrical step is to compare the measured six DAC buffer levels
and loaded output against the same code sequence before any claim about
the populated board. Record the stimulus, fitted parts, rail voltages,
instrument calibration and channel timing. No physical recording is included.
