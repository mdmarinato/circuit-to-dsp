# Preregistered physical-state recurrence precision

Base: `b5378aab2b0c4a66105b0979803f9ec6cce73670`. The
[native attribution report](native-host-precision-attribution-2026-12-31.md)
measured 15/15 and 6/15 qualified using binary64 FIR taps and
accumulation with the existing native direct-form recurrence.
Nine refusals remain. The kernel-only projection identified
same-input recurrence error, not only output representation.

Reuse the exact fifteen spots, both dyadic/impulse stimuli, actual
48 kHz host, internal rates/mappings, fixed binary64 FIR taps and
accumulation with existing binary32 I/O, 64-sample extra FIR
delay, original compiled Vult direct-form JS reference, and
unaltered 1e-7 V/V native time-domain and 0.001 dB/0.01 degree
discrete implementation gates. Replay all original widened-FIR rows
against the exact checkpoint 108 report SHA-256
`fdc0225e2d83553ae1fc664fc3fb8424759cfbc879d5a0906ac280fa973cb27d`.
No choose-best-form substitution or per-case tuning.

## Two separate experimental scalar kernels

For RC represent the state as capacitor voltage v. With h=1/(kRC),
B=h/(1+h), delta=-2B and A=1+delta, the exact recurrence is
v[n]=A v[n-1]+B(x[n]+x[n-1]). Observe C=v, R=x-v.

For series RLC choose normalized physical coordinates v=capacitor
voltage, w=inductor current times sqrt(L/C), and d=R/sqrt(L/C).
Let h=1/(k sqrt(LC)) and G=[[0,h],[-h,-d h]].
Compute A=solve(I-G,I+G), delta=solve(I-G,2G), B=solve(I-G,[0,h]).
Observations after the update: C=v, R=d*w, L=x-v-d*w.
Compare the algebraic state transfer c*(I-A z^-1)^-1 B*(1+z^-1)+D
independently to the original polynomial discrete transfer over the
same frequency grid using the existing complex reference allowance.
Retain the existing one/two-state coefficient, pole margin and target
stability guards; for the single compensated delta form also check
the effective rounded delta matrix. No guard or physical parameter
is relaxed or refitted.

- **Compensated delta:** calculate delta without subtracting rounded
  A-I coefficients; add increments to each physical state using
  explicit ordered compensated addition and scalar observation.
- **Ordered two-word physical states:** use the previous ordered
  scaled pair arithmetic for the actual A, B and output observation
  (one-state RC or two-state RLC), including exact-power-of-two
  coefficient normalization, existing interval stability guards and
  one scalar output. Do not output a high/low pair or use a custom
  double-precision host kernel.

Compile and execute both separate forms in actual JS and C++ Vult
and the widened causal polyphase host for all 15 spots (30
alternatives). Require candidate JS base waveforms match the original
direct JS within 1e-9 V/V for both stimuli; both compiled frequency
checks to the independent multirate theory meet existing limits;
native versus candidate JS and native versus original JS waveforms
each meet **1e-7 V/V** for both stimuli; final 256-sample impulse
tails ≤1e-12. Compare nominal analog error separately, not a native
implementation substitute. Record every assessment, input/source/
compiler/host identities, peaks and representability floors; distinguish
blocked guards, tool failures and measured refusals. Split-precision
state/output is a hypothesis about arithmetic, not a stability or
accuracy proof.

Repeat the three original irregular-block/reset state witnesses
for each form. They are software tests, not plugin/DAW performance.
No default, release, output format, device model, rate selection,
or product admission change follows from this experiment.
