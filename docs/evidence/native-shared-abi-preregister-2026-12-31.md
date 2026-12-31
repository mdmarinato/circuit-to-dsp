# Preregistered raw ABI fan-out from a shared diagnostic circuit

The [shared-observation study](native-shared-observations-2026-12-31.md) verifies a single physical state and causal
interpolation for each network. Its raw outputs qualified; test the
actual mono-to-multiple-observation ABI using two fixed nominal decks
from that cohort: RC:0 at 192 kHz ordinary (C,R), and higher-Q RLC:0 at
384 kHz ordinary (C,R,L). This is a diagnostic routing contract, not
a stereo or surround effect, stable export, or actual DAW claim.

Use the exact shared Vult tuple and C++ host arithmetic from the
measured study, with the standalone call-counter instrumentation
removed from the plugin wrapper (avoid shared global instrumentation
state). One plugin input, two or three ordered voltage outputs in a
single diagnostic bus. Preserve the shared interpolation/physical
state and independent observation residuals and decimators within
each instance. The wrapper has an explicit designated reset trigger.
At the 48 kHz host rate, report 64 samples raw latency, advance one
shared recurrence per internal sample, and reproduce the shared
standalone actual native outputs bit-for-bit. At 44.1, 96, 192 kHz
host rates report zero additional latency and use an explicit
diagnostic bypass: copy the mono input to the first output and
zero all other outputs (sum equals input). Returning to 48 kHz
reinitializes state; no click-free rate switching claim.

Build uniquely marked, owned Linux DPF CLAP and VST3 modules using
the same pinned compiler and SDK, no fast math or contraction.
Query actual input/output ports/bus channel counts and reported
latency on both raw ABIs. Channel labels in the ABI may be spatial;
only the manifest's ordered C/R[/L] diagnostic mapping is claimed,
not DAW routing. Use complete impulse, nonimpulse and both coherent
multitone sequences from the scalar ABI study, and one-frame,
irregular and fixed257 partitions. Require independent disjoint
buffers and explicit first-output alias of the mono input (read the
input sample before writing outputs); other outputs remain disjoint.
Exercise fresh instances, same-instance rate cycles and explicit
CLAP reset/VST3 reactivation. Preserve every selected row; no
selecting only successful outputs or changing numerical gates.
Use the exact standalone shared host output for each sequence and
verify 129's impulse/nonimpulse trace hashes before callback tests.

Also enable the validated Linux glibc guard for actual process and
CLAP reset callbacks: count only the same exported allocator APIs
and caller MXCSR control preservation, not general resource-free
or real-time deadline claims. Re-run all original 228 mono/stereo
ABI rows with the generalized raw host as a compatibility witness.
Keep raw timing separate. Record source/binary/host identities,
all output traces and exact failures, repeat measured report.
No production solver/default/plugin export or release changes.
