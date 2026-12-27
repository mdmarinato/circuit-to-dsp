# Windfisch VCO: measured-to-model qualification

**Status: blocked (no same-hardware simulation).** The two physical CV sweeps remain valid
measurement-only holdouts. This gate does not fit a circuit, give a conversion a pass,
or establish equivalence with the photographed/built board or its outputs.

```sh
python scripts/check_windfisch_model.py /path/to/local/pinned-measurement-directory
```

The gate uses the same hash-checked inputs and unchanged acquisition-order split as
`check_windfisch_cv.py`. It emits JSON and exits 2 for the verified but blocked
comparison; missing, changed or malformed inputs exit 1. It performs no network,
simulation, or audio I/O and does not vendor any upstream files.

## Why the match is blocked

1. [Pinned simulation schematic, Q3/Q4](https://github.com/Windfisch/analog-synth/blob/c305a21f717dfa2cc809e3488e7512d5c711304a/simulation/vco/vco.sch#L735-L765)
   uses two BC546B model instances. The
   [measurement notes](https://github.com/Windfisch/analog-synth/blob/c305a21f717dfa2cc809e3488e7512d5c711304a/measure_vco/experiments/20190625_1v_per_oct_response/README.md)
   name a BCM847 matched device and hand-matched BC547B devices in separate runs.
   A BCM847 alternative noted on the drawing is not an instantiated simulator model.
2. The experiment notes identify a source revision for acquisition but do not bind
   the runs to an as-built VCO schematic revision or BOM. The
   [development-board notes](https://github.com/Windfisch/analog-synth/blob/c305a21f717dfa2cc809e3488e7512d5c711304a/hardware/vco_mk1/README.md#differences-from-the-schematic-rev01)
   document deviations on rev01, including Q1 populated with Q2/Q3 and J5 omitted,
   uncompensated parts and different resistor values. These notes cannot be carried
   back to either run without a documented hardware link.
3. The nominal 9 V battery is not a trace of the circuit's rail voltages or
   temperature. Effective CV calibration, trim settings, and output tap/load are
   not specified per run. The nominal DAC scaling used for analysis does not
   supply those facts.
4. The [upstream license note](https://github.com/Windfisch/analog-synth/blob/c305a21f717dfa2cc809e3488e7512d5c711304a/README.md#licensing)
   excludes the simulation libraries from the project's GPL grant.
   No vendor model has been copied or replaced by a look-alike model.

## Next admissible comparison

Bind exactly one measured run to the populated board, CV/trim and output conditions;
verify pin topology and lawful models for that exact run. Then freeze the original
holdout before fitting any parameter and report slope and error on the unchanged
holdout, with an inverted-CV control that must fail the signed slope test.
A separate exploratory model must remain labeled as such.
