# Equilibrated algebraic MNA: six active fixtures

The [preregistered study](mna-equilibrated-active-preregister-2026-12-30.md)
is an explicit experimental opt-in, not an extension of the automatic
converter. The ordinary raw algebraic guard remains unchanged.

A deterministic power-of-two row/column equilibration solves the scaled
system, reconstructs the original variables and checks the componentwise
backward residual in the original unscaled equations. The same 1e10
condition bound applies to the scaled block, with exponent bounds of
+/-40 and a residual bound of 64 binary64 eps (1.4211e-14).
Singular, nearly singular and unsupported scales still refuse.

| Fixture | Raw condition | Scaled condition | Original backward error | JS probes | Native probes | Native conservation |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Ideal Sallen-Key | 1.00026 | 1.00026 | 0 | 7/7 | 7/7 | pass |
| Reversed ideal Sallen-Key | 1.00026 | 1.00026 | 0 | 7/7 | 7/7 | pass |
| Finite follower | 1.00000e6 | 4.05178 | 1.137e-16 | 9/9 | 7/9 | fail |
| Finite inverter | 6.87501e9 | 3.97960 | 1.383e-18 | 10/10 | 8/10 | fail |
| Follower holdout | 4.00020e4 | 2.24832 | 2.158e-18 | 9/9 | 7/9 | pass |
| Inverter holdout | 1.54906e10 | 6.44417 | 7.739e-17 | 10/10 | 8/10 | fail |

All six cases have measured independent ngspice reference and compiled
JS conservation passes, with 52/52 individual JS probes and 44/52
native probes. Only 2/6 cases satisfy every criterion; status remains
**incomplete**. The formerly blocked inverting holdout is measured
rather than excluded. Its raw node and Eraw current still fail native
waveform checks: their nearest binary32 floors are 2.555e-6 V and
1.952e-9 A/V, exceeding the unchanged 1e-7 V and 1e-9 A/V limits.
The nominal finite follower/inverter floor observations from the
previous unscaled study remain qualitatively unchanged. A passing
scaled algebraic solve is not physical or native qualification.

Reproduce offline (nonzero study exit is expected for incomplete native
qualification):

    python -m scripts.check_mna_equilibrated_active
    python -m unittest discover -s tests -p test_experimental_mna_equilibration.py -v

Five focused controls and 41 experimental tests passed. The default
guard still rejects the inverting holdout; the equilibrated opt-in
passes its JS and reference conservation tests. No active CLI profile,
threshold relaxation, hardware, DAW or Studio claim.
