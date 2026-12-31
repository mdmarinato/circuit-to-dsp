# Full-sample passive discrete graph conservation

The [preregistered study](mna-time-conservation-preregister-2026-12-30.md)
uses six fixed passive RC/RLC graphs and five graph-derived
observations per graph, compared against the unreduced full
trapezoidal MNA reference. It checks all non-ground nodes,
including the independent source branch at IN, with the paired
trapezoidal branch currents over consecutive samples. Capacitor
drops, inductor constitutive relations and source voltage are
checked independently of the reduced state coordinates.

All six reference, ordered JS and native graphs passed **all**
temporal conservation checks with the fixed propagated budgets.
The worst native normalized KCL residual is 0.03254 of its
allowance, the largest native constitutive residual is 0.06267
of its allowance. All twelve negative controls (VIN current
sign reversal and one capacitor drop reversal per graph) are
detected. Individual waveform/terminal results remain distinct:
26/30 JS and 26/30 native probes qualify; the reversed mixed RC
case retains four terminal refusals even though its graph
conservation passes. Five of six cases fully qualify.

An opt-in `--trace-file` stores the actual finite sample vectors:
six cases × five observations × three traces × 4096 samples,
in exact little-endian binary64 byte order (2,949,120 bytes).
The verifier requires an exact bounded regular file and report
identity, regenerates the independent unreduced reference and
the complete graph-derived ordered source identities, checks
binary32 native representability, re-derives all waveform flags,
all KCL/constitutive residual metrics and orientation negative
controls directly from the recorded samples. The optional
`--remeasure` regenerates the report and every trace byte in the
same toolchain, rather than executing supplied code. This checks
the full measured numerical evidence, not its external
authenticity or hardware behavior.

    python -m scripts.check_mna_time_conservation --trace-file traces.f64le > report.json
    python -m scripts.verify_mna_time_conservation report.json --trace-file traces.f64le --remeasure

The first command intentionally exits nonzero while the original
terminal refusal persists. The two artifact files are generated
locally and are not committed to Git; an existing trace path is
never overwritten. The static verifier returns verified=true
and status=incomplete, not complete qualification.

    python -m unittest discover -s tests -p test_mna_time_conservation.py -v
    python -m unittest discover -s tests -p test_mna_time_conservation_receipt.py -v

Three temporal study tests and four trace receipt tests cover
the actual numerical relations, fixed scope, original terminal
refusal and corrupted trace/source/flag/relation/control
mutations. No CLI, product gate, hardware or DAW claim.
