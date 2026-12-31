# Preregistered native binary32 oversampled host

Base: `6236d81b637c01fe902ee92a6f7199d04d141c80`. The
[polyphase JS diagnostic](polyphase-host-fidelity-2026-12-31.md)
retained prior direct-host identities. This is the next **native**
software gate, not a product plugin or DAW claim.

Compile the prior fixed-coefficient diagnostic Vult source to native
C++ for each declared internal sample rate. Use IEEE binary32
Vult state, binary32 FIR taps and sequential binary32 sum,
with C++17 and FMA contraction disabled. A streaming circular
polyphase interpolator retains 65 base samples; the decimator only
evaluates the selected output phase, keeping 64L+1 high-rate samples.
Use the exact prior causal taps and delay, not a redesigned filter.
Factor 1 applies the kernel without FIR. Record generated source,
header, harness, compiler and trace hashes; do not substitute a
Python emulation for the actual C++ executable.

Freeze the twelve nominal spots from the internal-rate study
(`SPOTS` in check_nominal_rate_fidelity.py) plus RC C and RC R
at 96 kHz ordinary and higher-Q RLC L at 96 kHz prewarp (15 attempts).
For each use the previous 8192-base-sample impulse and 4096-base-
sample dyadic nonimpulse. Compare actual native base-rate output
against the actual compiled JS kernel with the already measured
polyphase host, using existing native waveform absolute limit
1e-7 V/V for both stimuli. Compare native impulse complex DFT
against the previous independent multirate theory using maximum
0.001 dB and 0.01 degree and final 256 sample peak ≤1e-12 V/V.
Record the same delay-aligned nominal frequency target separately,
as well as JS qualification, native errors and binary32 nearest
representation floors; a failed native criterion is an explicit
refusal, not a reason to loosen the gate or discard a case.
Retain the exact input identities, population and all failures.

Independently exercise the same native resampler with a kernel
bypass (wire) for 2x/4x/8x, require peak exactly 64 base samples,
0.02 dB and 0.1 degree passband after declared delay, and compare
against the prior wire result. Reuse the same three irregular
block-state spots from the prior study; reset at every block is a
negative control. Whole stream versus state-preserved partitions
and a fresh initialization must reproduce bit-for-bit; deliberately
resetting at each block must differ by >1e-6 V/V. A block marker
itself must not emit an extra sample.

This gate checks native float32 software, not full native plugin
host ABI or real DAW behavior. A successful wire test does not
requalify binary32 image/alias controls; nonlinear oversampling,
native timing/deadlines, actual plugin latency reporting and
physical audio loopback remain separate future work.
