# Preregistered final-output residual filters

The [actual residual attribution](native-holdout-spectral-attribution-2026-12-31.md)
localizes three holdout relative-frequency refusals to the final
binary32 quantizer despite passing pre-output frequency responses.
Compare fixed alternative output error-feedback filters on the
same seven observations (three refusals and four controls),
unchanged selected rates and impulse horizons, plus the existing
nonimpulse stimulus. Preserve all previous reports.

For each adjusted scalar a[n], output y[n] = round32(a[n]) and
store e[n] = a[n] - y[n] with initial/reset history exactly zero.
Use the explicit descending-delay polynomial
NTF(z) = 1 + sum(a_k z^-k) by computing the adjusted input
d[n] - sum(a_k e[n-k]), in increasing k order with binary64
multiplications/additions and no FMA. All variants change only
the final output quantizer; the input residual, actual Vult
scalar, interpolation/decimation state and coefficients are
unchanged.

Freeze eight realizations, with a common fixed notch frequency
of 21000 Hz at the 48000 Hz base rate. The baseline is the
existing operation sequence, not reimplemented or adjusted.

| Name | NTF |
| --- | --- |
| baseline | (1-z^-1) |
| dc2 | (1-z^-1)^2 |
| nyq1 | (1+z^-1) |
| nyq2 | (1+z^-1)^2 |
| ends1 | (1-z^-2) |
| ends2 | (1-z^-2)^2 |
| dc_high | (1-z^-1)(1-2cos(2π*21000/48000)z^-1+z^-2) |
| dc2_high | (1-z^-1)^2(1-2cos(2π*21000/48000)z^-1+z^-2) |

No coefficient is selected or fitted from these measured
outcomes; no dither, output scaling or rate selection is added.
Execute all 56 realization/observation combinations using actual
compiled Vult C++ and joint native causal host with the original
two stimuli. Check that all baseline raw native hashes and
captured pre-output impulse values exactly match prior reports,
and the pre-output sums are byte-identical across all modes for
both stimuli. Independently reproduce each variant's output
rounding from its actual captured pre-output sums. Check
partitioned, fresh and deliberately reset nonimpulse traces.

Use the same actual candidate and original/stable compiled-JS
hashes, independent frequency theory, tail and nominal targets.
Record all relative implementation errors and absolute waveform
errors against candidate C, original J and stable S. A
diagnostic output-stage pass requires unchanged native
0.001 dB/0.01 degree, tail 1e-12, nominal 0.5 dB/1 degree,
absolute native vs C/S 1e-7 V/V, C-vs-S 1e-9 V/V and
partition/reset controls. Separately record the original J-based
gate (including C-vs-J 1e-9 and native-vs-J 1e-7) even where
that old reference still refuses. An extended impulse diagnostic
does not overwrite any finite-capture original qualification.

Report which variants, if any, recover all three target frequency
refusals and preserve the four matched controls under the entire
diagnostic gate. Retain all 56 combinations and any tool failure.
Repeat complete actual evidence. This is not a wider audio
qualification: held-out stimuli, arbitrary amplitudes, other
formats, plugin wrappers, real-time and physical/DAW conditions
would need separate tests before any new product profile.
