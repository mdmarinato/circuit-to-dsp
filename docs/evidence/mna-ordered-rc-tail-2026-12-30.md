# Passive RC extended terminal diagnostic

The [preregistered follow-up](mna-ordered-rc-tail-preregister-2026-12-30.md)
keeps grounded_asym and mixed_reverse (the two known incomplete
nonimpulse cases) and grounded and mixed as complete controls.
No device values, orientation, source coefficients, native limits,
or original capture are changed.

For all four circuits the independently rerun original 4096-sample
report matches its complete checkpoint 55 case report exactly,
including all five source/probe/measurement identities. Each
16384-sample diagnostic appends only zeros. All 20 probes retain
the exact 4096-sample prefixes of all four independently rendered
traces (80 trace-prefix hashes): full-MNA reference, ordinary JS,
ordered JS and ordered native float32. Source and generated
native/JS identities also match. The extended full-MNA
componentwise residual stays below 1.081e-19, within its fixed
bound, on every case.

| Case | Original ordinary / ordered JS / ordered native | Extended diagnostic |
| --- | ---: | ---: |
| Grounded | 5/5 + 5/5 + 5/5 | 5/5 + 5/5 + 5/5 |
| Grounded asymmetric | 1/5 + 1/5 + 3/5 | 5/5 + 5/5 + 5/5 |
| Mixed | 5/5 + 5/5 + 5/5 | 5/5 + 5/5 + 5/5 |
| Mixed reverse | 1/5 + 1/5 + 1/5 | 5/5 + 5/5 + 5/5 |

The original subset retains 12/20 ordered JS and 14/20 ordered
native passes. The longer diagnostic reaches 20/20 for each
observed target, but does not promote either original refused
case. On the affected ground-asymmetric OUT probe the independent
reference terminal falls from -4.514679318e-8 V/V to -1.152639416e-30
V/V. The mixed-reverse middle node falls from 1.777087547e-8 V/V
to 1.013050820e-31 V/V. For these slow cases the actual ordered
native peak waveform differences remain below 7.293e-9 V/V,
with the same 1e-7 V/V waveform bound, and both original controls
remain qualified. This separates the finite-window terminal
refusal from an actual waveform discrepancy on these inputs.

    python -m scripts.check_mna_ordered_rc_tail
    python -m unittest discover -s tests -p test_mna_ordered_rc_tail.py -v

The script returns a measured diagnostic report, not a new
product receipt. The original fixed population, limits and
qualifications remain unchanged. No new supported DSP topology,
arbitrary-duration behavior or physical correspondence is implied.

## Complete original and extended trace receipt

The optional `--trace-file` retains all four exact vectors
(independent reference, ordinary JavaScript, ordered JavaScript
and native scalar) for each of the 20 graph observations at
the original and extended lengths. The fixed record order is
four cases, sorted labels, then 4096 and 16384 samples; all
samples are little-endian binary64. There are 160 complete
traces and 13,107,200 bytes, rather than only the 80 prefix
hash witnesses.

The verifier requires the complete bounded regular artifact
and report identity. It regenerates the independent reference
and the exact original and ordered sources, checks native
binary32 values, re-derives waveform peaks, normalized ratios,
terminals and all decisions directly from the supplied samples,
and checks the original prefixes byte-for-byte before accepting
the long trace. It also optionally compares each original report
with the prior six-case RC study.

All four original case reports match the checkpoint 55
nonimpulse records. Static verification reports 80 matching
prefix traces, the original 12/20 JS and 14/20 native decisions,
and the extended diagnostic 20/20 for each target. It does not
promote the original shorter captures.

    python -m scripts.check_mna_ordered_rc_tail --trace-file rc-tail.f64le > rc-tail.json
    python -m scripts.verify_mna_ordered_rc_tail rc-tail.json --trace-file rc-tail.f64le --prior-rc ordered-rc.json --remeasure

Five focused tests passed, including wrong complete reference,
native binary32 value, changed waveform/terminal/flag and prefix
or source identities even if the payload hash is updated.
The renderer and report remain offline diagnostic software;
neither artifact is committed, and supplied code is never run.

The explicit local remeasurement regenerated the full report and all
13,107,200 original/extended artifact bytes exactly. All four
prior case matches and all 80 verified prefixes remained intact.
