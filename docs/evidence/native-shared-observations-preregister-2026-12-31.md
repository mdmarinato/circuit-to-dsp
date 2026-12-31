# Preregistered shared physical state and multi-observation native host

For the frozen 15 common-rate decks and their 40 oriented outputs
from the [common-rate cohort](native-adaptive-rate-2026-12-31.md), the individually compiled scalar kernels each
execute identical physical state recurrences. The existing diagnostic
checks exercise their independent output traces, not a single
shared-state kernel. Test whether one actual Vult tuple-returning
kernel can advance the physical state once per sample and provide
all observations, while preserving each exact scalar trace.

Use the exact checkpoint 122 report and unchanged common rates/modes,
and the [independent reference experiment](native-independent-reference-2026-12-31.md) separately; retain old
and alternative statuses without silently promoting a previous refusal.
Construct the shared Vult source by checking the state recurrence prefix
and updates are byte-identical across every shaped scalar source
for a given network. Retain the prefix once, namespace each
observation suffix and its independent residual state, retain the
same state updates once, return the ordered tuple (C,R[,L]).
Use actual compiled Vult JS and native C++ and the generated tuple
return getters. Check the actual emitted sources have one recurrence
context, and use exactly one tuple call per internal sample, not a
separate call per observation.

At the base-rate host, share the exact original widened interpolation
ring, input rounding residual, phase/index loop and kernel call.
Keep the existing widened decimator history, accumulation order
and output rounding residual **separately for each observation**,
and preserve 64 base-rate sample delay. Use the same filter taps,
compiler flags, actual impulse and nonimpulse sequences and
irregular partition/reset behavior as the frozen scalar study.
Require byte-identical raw base-rate output trace hashes for every
output against checkpoint 122's actual candidate JS and native
traces (not merely nominal transfer accuracy), as well as explicit
raw conservation against the binary64 wire. Replay each output's
native waveform/frequency/nominal and reference statuses separately:
an exact shared trace must not erase original scalar refusals.
Negative controls: omit an output from the sum; deliberately
reset the shared history on block boundaries; permute the output
mapping and require refusal. Preserve all 15 decks and 40 outputs,
including blocked/refused rows; repeat entire report.

Record actual emitted code identity, shared kernel call count per
input sample, and structural FIR work estimate compared with
individual scalar hosts (not universal measured timing). This is
a diagnostic shared realization, not a new product export,
a stereo plug-in claim or physical hardware/DAW admission.
