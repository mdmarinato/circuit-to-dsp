# Inspect an explicitly declared two-stage CMOS startup topology

Run the opt-in offline diagnostic with a small typed JSON document:

```sh
python -m circuit2vult.cmos_startup_inspect fixtures/cmos_startup/inspection_only.json
```

The fixture is independently authored and illustrates the schema, not a
physical model, a simulation result, or a reformatted external deck.
The command reads the specified file and reports JSON to stdout. It
does not run SPICE, load model files, produce audio, or write artifacts.
Exit code 0 means a diagnostic report was produced, not that conversion
succeeded; malformed or non-profile input exits 2.

The input declares four exact D/G/S/B mappings, an OUT/0 unloaded
boundary, and the feedback branches, including the capacitor between
OUT and TIMING rather than ground. It explicitly records MOS level,
polarity, source-tied bulk, SI geometry and model coefficients,
temperature in Celsius, and one of two separate declared DC source
startup modes: zero stored charge without a DC operating-point solve,
or initialization by a DC operating-point solve. The source digest and
declared per-device data survive inspection. Provenance indicates the
typed document declared those facts, not that another simulator,
physical device, or CAD source confirmed them.

`topology_matches` can be true even when parameters or startup remain
unresolved. Inspect `diagnostics` for mismatched terminal mappings,
missing geometry or model coefficients, unsupported parasitics, missing
startup semantics, or a changed load/feedback path. The report is always
`inspection_only`, with `export_ready: false`. Even zeroing unsupported
parameters cannot bypass the unqualified two-stage solver gate.

The [CD4049 cross-engine lab result](xyce-4049-reference.md) remains
separate. Neither its original SPICE bytes nor arbitrary SPICE are
accepted by this command or newly accepted by the product. The
[isolated loaded inverter](ideal-cmos-inverter-lab.md) proves an external
load/charge case; it does not qualify the full topology or reproduce the
device parasitics. The next numerical gate remains a dynamic inverter
with internal parasitics in both switching polarities and complete
chosen startup intent.
