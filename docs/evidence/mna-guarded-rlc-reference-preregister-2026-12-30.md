# Preregistered reference-only study of the guarded weak RLC

Base: e2c735644e01d66f2e1e0b7d2f1d3b33e544ef16.

The prospective modal holdout retained the original two-state
guard for long_weak_damping-RLC (R=0.47 ohm, L=100 mH,
C=100 nF). Test the reason for that refusal without changing
it. Use the existing moderately_underdamped-RLC (47 ohm,
10 mH, 100 nF) as a reference control, with the same RLC series
order and original dyadic step/noise input.

First require the existing checked RLC model to refuse the
weak fixture with its existing guard and accept the moderate
reference control. Exercise the real opt-in RLC audit and
kernel CLI on the weak fixture in disposable destinations;
both must refuse without publishing a bundle. Do not generate
or run an unqualified Vult candidate.

Separately, stamp the full small authored series circuit from
its fixed R/L/C values for independent reference analysis only;
this path must not call reduced kernel synthesis or a product
export. Reconcile the control descriptor matrices against the
existing checked graph. On each full reference, apply the
unchanged 16384-sample modal diagnostic, retaining the first
two zero-tail sample fit and original physical-unit validation
allowance.

For both cases also evaluate the independent series impedance
division in Decimal at 64 and 96 digits for the original input
followed only by zeros to 524288 samples. Derive the OUT and
capacitor voltage from the C divider and the oriented
inductor current from the R divider divided by R. Require
Decimal convergence after float64 conversion within 1e-14
V/V or 1e-16 A/V; compare its initial 16384 samples against
the independent unreduced trapezoidal MNA reference using
the existing modal diagnostic physical-unit allowance.

Compare the already estimated 1e-10/1e-8 quiet indices to
the last above-threshold index in the finite long Decimal
reference. Do not infer behavior beyond the measured trace
or claim an interval proof. Keep any reference disagreement,
blocked guard or extrapolation visible; never change the
original product qualification, maximum capture, defaults or
CLI. This is software reference-only evidence.
