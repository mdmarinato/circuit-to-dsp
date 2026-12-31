# Ordered active MNA: nonimpulse test against full reference

The [preregistered study](mna-active-nonimpulse-preregister-2026-12-30.md)
reused the 4096-sample dyadic step/seeded noise/zero-tail sequence and
all six active circuits. It compares to an unreduced MNA numerical
reference, not a new independent ngspice transient or hardware capture.

The initial binary64 full transition and direct per-sample solve both
failed the unchanged componentwise residual gate for three finite
cases. A fixed one-step wider-precision residual refinement exposed
alternating roundoff in algebraic rows during the zero tail.
Enforcing derivative-free rows as instantaneous constraints is
equivalent for consistent prior states. Normalizing the RHS magnitude
before the binary64 pivoted solve also prevented underflow during the
very long zero tail. The final full reference uses these explicit
operations and 64-bit mantissa longdouble accumulation; platforms
without wider-than-binary64 residual arithmetic refuse. All six
reference solves pass the unchanged 64 binary64 eps residual bound,
with observed maxima below 1.09e-19. This is a verification reference,
not a native state or output format, and does not adjust any gate.

| Fixture | Ordinary JS | Ordered JS | Ordered native | Full reference scaled condition |
| --- | ---: | ---: | ---: | ---: |
| Ideal Sallen-Key | 7/7 | 7/7 | 7/7 | 4.704 |
| Reversed ideal | 7/7 | 7/7 | 7/7 | 4.704 |
| Finite follower | 9/9 | 9/9 | 8/9 | 3.918 |
| Finite inverter | 10/10 | 10/10 | 9/10 | 5.642 |
| Follower holdout | 9/9 | 9/9 | 9/9 | 4.183 |
| Inverter holdout | 10/10 | 10/10 | 9/10 | 10.449 |

Both JS realizations pass 52/52 probes against full MNA. The maximum
voltage/current errors of the ordinary JS are 1.036e-10 V and
1.038e-13 A/V; the ordered JS reduces these to 6.395e-14 V and
4.857e-17 A/V. Native achieves 49/52 under the unchanged waveform/tail
gates. Fifty-one of 52 native maximum errors equal the nearest
binary32 floor for the actual ordered JS trace. The three remaining
refusals are raw internal voltages: follower 4.758e-7 V,
inverter 4.729e-7 V, and inverter holdout 9.518e-7 V, each equal
to its floor above the 1e-7 V gate. All Eraw current probes pass this
lower-amplitude stimulus. Three of six circuits fully qualify for
this sequence, not for arbitrary inputs; the impulse study remains
47/52 under its own gates.

Input SHA-256:
`471ff017484520abcc8843b61a68b9c320f60139fb59c2292bee4b4fa18f31f8`.

    python -m scripts.check_mna_active_nonimpulse
    python -m unittest discover -s tests -p test_mna_active_nonimpulse.py -v

The study intentionally exits 1 while native status remains incomplete.
Four focused tests passed (six full references, instantaneous input
constraint, invalid/singular negative controls and actual compiled
nonimpulse holdout). No product expansion, no relaxation.
