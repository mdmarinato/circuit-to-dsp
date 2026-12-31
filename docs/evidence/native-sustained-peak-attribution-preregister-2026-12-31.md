# Preregistered sustained exact-bit peak attribution

The [second independent shared sustained cohort](native-second-holdout-shared-2026-12-31.md)
(frozen report SHA256 `ec72f6e75b22924af7f202ddd8298bb4c49f956ea351d672ed181437937c6b8b`) preserves two
absolute waveform refusals at amplitude 0.8 in the high narrow
prewarped RLC capacitor and inductor lanes, despite passing
coherent gain/phase, precision and state tests. Freeze both the
baseline and observation-policy output modes for those two
observations, the resistor on that same stimulus as a control,
their same 0.08-amplitude observations and matched high moderate
capacitor/inductor 0.8 controls. The seven observation/stimulus
rows give ten distinct scalar captures (C has two fixed modes,
R/L retain the same baseline in both strategies). Reproduce the exact actual native
binary32 output E and pre-output binary64 sum D from the prior
literal bit witnesses, and independent compiled C, stable S and
original J hashes, on identical binary32-input synthetic stimuli.

Attribute in the time domain on the complete traces: E−S =
(E−D)+(D−S), plus S−C/J recorded separately. Check signed closure
at the worst E−S and E−C samples and the maxima of each layer,
with exact D/E bit capture and independent quantizer replay.
Report values and hexadecimal binary32 code at the worst samples,
and count samples exceeding the 1e-7 V/V unchanged budget.
Separately compute nearest binary32 of D and nearest binary32 of
S and C with correctly rounded casts; these are counterfactual
diagnostics only, not actual native replacement. The nearest-to-S
error is a lower bound on any binary32 waveform deviation from
S at each sample. Check whether a binary32 code within both
C/S allowances exists by comparing the intersection of their
closed 1e-7 intervals with the adjacent float32 codes.
Retain actual coherent-window 0.001 dB/0.01 degree gate, exact
state witnesses and previous refusals; report counterfactual
frequency metrics separately. No new output mode is chosen or
admitted and no threshold is altered during attribution.
Repeat complete actual reports.
