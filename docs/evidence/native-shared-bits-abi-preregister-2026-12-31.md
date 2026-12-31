# Preregistered exact-bit policy raw plugin fan-out

After the standalone shared tuple proves exact scalar identity, test
the fixed per-observation policy in real raw CLAP and VST3 callbacks.
The frozen [standalone result](native-shared-bits-policy-2026-12-31.md)
has SHA256 `805546ef175837394b2e1849405429ec49939d4e4beaff83928636e18907d28c`.
Freeze three diagnostic-only mono-input fan-out modules: development
rc:0 at 192 kHz ordinary (two outputs), holdout high moderate RLC at
384 kHz prewarp (three outputs), and holdout low moderate RLC at
384 kHz ordinary (three outputs). All use Nyq1 on C and baseline on
R/L; preserve each original-horizon refusal from the standalone
reports, including the low moderate original impulse, and test its
separate extended 32768-sample impulse as a separate condition.

Build actual Vult/C++ and pinned DPF SDK from fresh owned source
artifacts. Keep the previously supported/stable plugin profiles and
historical wrapper identities completely unchanged. Extract the
actual qualified shared host body, omitting only external trace/call
instrumentation; callback output is raw binary32. Verify exact
generated source/header identity and bit-for-bit scalar and shared
standalone outputs on both original stimuli and relevant extended
impulse. No decimal transport in the actual callback analysis.
Also use two existing synthetic sustained multitone amplitudes
0.8 and 0.08 (new evidence for these selections); retain all results
whether qualified or refused. Compare every lane to the independent
stable and candidate compiled JS references and those same original
gain, phase, tail, absolute and nominal gates. Preserve separate
historical original-J reference status and all original short-horizon
and physical pole refusals. No widening of gates.

Use the previously verified raw host adapters: exact channel counts,
64 samples raw latency at 48 kHz, zero latency and first-channel-only
bit-exact bypass at unsupported 44.1/96/192 kHz. Exercise three
partitions including first-output alias/disjoint, fresh state, explicit
reset and same-instance unsupported-rate cycle. Use the actual bounded
exported allocator and caller MXCSR guard, with positive negative and
inactive controls; report observed callbacks and resource limits.
Timing is descriptive only. Repeat complete actual normalized reports.
This does not establish DAW interoperability or hardware equivalence,
nor authorize any release or production admission.
