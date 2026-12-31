# Preregistered native host precision attribution

Base: `4acfa428c8aa2fe59ea843c406fd6186eedb16a8`.
The [native binary32 report](native-polyphase-host-2026-12-31.md)
measured 15 selections, 5 qualifications and 10 waveform refusals.
No final binary32 representation floor exceeded 1e-7 V/V, and the
native 8x wire differed from the JS wire by 5.73e-7 V/V. Attribute
the error without changing any previous kernel source, stimulus,
mapping, taps, delay, population or threshold.

Repeat all fifteen frozen native selections and both previous
stimuli. Require each baseline actual native and JS raw trace hash,
compiler/source identity, result classification and population
match the exact 106 report (SHA-256
`7fedfc1cc969870b2785e195e091c32036773f441ef25cc4456d78cb9520ddd6`).
The unmodified host remains the baseline. Separately compile two
actual candidate host variants using the same generated Vult kernel:

1. Keep binary32 taps and histories, but accumulate both
   interpolation and decimation sums in binary64; explicitly
   round the interpolator output into the native binary32 kernel
   and final host output to binary32.
2. Also retain binary64 FIR taps from the exact previous coefficients,
   still rounding native kernel input and final output to binary32.

Use FMA contraction disabled, same polyphase history/order, raw
base frequency and delay treatment, same 1e-7 V/V waveform limit,
same 0.001 dB/0.01 degree implementation limits and final tail.
Record every attempted alternative and every refusal. Source/harness
identities are distinct; neither is a silent product substitution.
Factor-one versions should produce identical results because no
FIR is present.

Isolate the actual native kernel by supplying the JS polyphase
internal input explicitly rounded to binary32 to the same generated
C++ recurrence, bypassing FIRs inside the native executable. Compare
the actual high-rate kernel output with compiled JS on both original
and identically rounded internal input. Decimate these native kernel
traces with the existing JS double polyphase FIR and explicitly
round final output to binary32; compare against the prior full JS
host, retaining the same waveform/frequency diagnostics. This is
a **projected kernel-only observation**, not a native host
qualification. Record input quantization versus kernel precision
versus projected output errors for both stimuli. Do not infer a
causal attribution solely from a smaller aggregate error; retain
raw trace hashes and all components.

Repeat wire and state controls for the two widened FIR variants
where feasible, and report blocked tools separately rather than
claiming unsupported validation. No relaxed gate, no default change,
no live DAW/hardware or performance claim.
