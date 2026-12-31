# Preregistered independent stable compiled-JS reference

The [Decimal attribution](native-js-roundoff-attribution-2026-12-31.md)
localized four [common-rate cohort](native-adaptive-rate-2026-12-31.md)
refusals to the original binary64 direct recurrence. It did not
authorize promoting those refusals. Prospectively test a second,
independently constructed reference with the same numerical
limits and the same frozen 40 selected outputs (five RC decks
at 192 kHz ordinary, ten RLC decks at 384 kHz ordinary).
Retain the exact previous report and original 36/40
qualification separately, even if the alternative passes.

Construct the new compiled Vult JS reference S directly from
implicit trapezoidal branch equations, not the candidate
ordered split-state implementation or original polynomial
recurrence. Use physical capacitor voltage and, for RLC,
unscaled branch current in amperes as states. For RC,
h=1/(k R C), v_next=((1−h)*v + h*(x+x_previous))/(1+h),
C=v_next and R=x−v_next. For RLC, let k=2*internal rate,
u=x+x_previous and s=i_next+i. The simultaneous trapezoid
equations give

```text
s = (u - 2*v + 2*k*L*i) / (k*L + R + 1/(k*C))
i_next = s - i
v_next = v + s/(k*C)
C = v_next
R_voltage = R*i_next
L_voltage = x - v_next - R_voltage
```

Use actual compiled JS with the same causal FIR paths and raw
delay. Derive independent Decimal high-rate difference-equation
coefficients directly from the same physical values for both
orders, 70 and 90 digits, independent long-double FIR
decimation. Compare S to D on every impulse and nonimpulse
under the unchanged 1e-9 V/V gate, verify S and D spectra
against independent discrete theory (0.001 dB / 0.01 degree)
and original tail limit, then compare actual candidate JS
to S at 1e-9 V/V and actual native to S at 1e-7 V/V.
The native implementation, candidate frequency, nominal, state
and oriented conservation gates must be separately replayed;
verify the original candidate/native and original direct-JS
trace identities against checkpoint 122. Use identical inputs;
record all old and new qualification outcomes, not only four
previous failures.

Reconstruct S oriented voltage sums against the same raw
binary64 causal wire with the previous per-output-derived
conservation allowance; assess negative controls (omitted
output and one independently perturbed branch resistance)
without substitution of a passing reference. Freeze the
entire cohort before measurement and repeat. This is a new
diagnostic reference experiment: do not silently overwrite
the original gate/history, tune values to pass, change the
stable solver/default or claim product/DAW/physical admission.
