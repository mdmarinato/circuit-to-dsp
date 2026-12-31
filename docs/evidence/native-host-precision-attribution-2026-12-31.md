# Native host precision attribution

[Preregistered experiment](native-host-precision-attribution-preregister-2026-12-31.md)
· [Original native host](native-polyphase-host-2026-12-31.md)

Reproduce the original native report, then pass its exact pinned
bytes to `python -m scripts.check_native_host_precision_attribution --prior previous.json`.
No kernel coefficients, source, stimulus, mapping, delay, taps or
acceptance thresholds were changed; only FIR accumulation and tap
representation were varied in separate actual C++ hosts.

All fifteen baseline rows reproduced exactly, including the actual
native/JS raw identities, five qualifications and ten refusals.
Both widened-FIR implementations executed all fifteen attempts:

| Native host | Qualified | Refused |
| --- | ---: | ---: |
| Original binary32 taps and sums | 5 | 10 |
| Binary32 taps, binary64 accumulation | 6 | 9 |
| Binary64 taps and accumulation | 6 | 9 |

Both recover the RC resistor (high-pass) at 96 kHz ordinary on the
unchanged waveform and implementation gates, but neither recovers
the nine remaining refusals. The factor-one controls and original
qualified cases remain qualified. Native wire and irregular block
state controls all measure successfully for both alternatives.
At 8x the prior wire difference from JS (5.731e-7 V/V) drops to
3.672e-8 V/V in both widened variants. This provides a separate
measured indication that FIR accumulation contributed to error;
it does not imply that every refused waveform was a FIR problem.

The actual native-kernel-only observation uses an identical rounded
high-rate JS input and the native compiled recurrence. Its raw
output is projected with the existing double FIR decimator and then
rounded to binary32, not claimed as a complete native qualification.
The projection still differs from the JS path on the nine remaining
refusals, e.g. RC capacitor 192 kHz ordinary nonimpulse peak
7.6001e-7 V/V, higher-Q RLC resistor 384 kHz ordinary 1.2696e-6
and higher-Q RLC inductor 192 kHz prewarp 1.3421e-6. The recovered
RC resistor at 96 kHz projection peak is 6.994e-8 V/V.
The report separates input-only rounding and same-input kernel
errors from the base projection; it does not assign a numerical
cause from an aggregate error reduction alone.

Next examine exact coefficient representability and recurrence
ordering/delta or compensated state candidates using the same fifteen
attempts. Preserve the original refusals and require independently
measured complete gates for any alternative. No product profile or
default was changed. Two complete attribution runs were byte-identical (188263-byte JSON; SHA-256
`fdc0225e2d83553ae1fc664fc3fb8424759cfbc879d5a0906ac280fa973cb27d`).
Eight focused native/attribution tests passed.
