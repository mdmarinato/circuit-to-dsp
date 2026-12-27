# Static NPN: reverse junction and Early-voltage controls

This numerical experiment uses an authored, idealized NPN with a
declared forward and reverse beta, not a fitted 2N3904 or a finished
synthesizer. Six base voltages (0.15–0.71 V) and 29 collector voltages
(0–2 V) exercise 174 points per mode. The base-collector junction can
be forward or reverse biased on this grid. Each mode uses the same
voltages and ideal transport parameters.

Compare terminal currents read from three ngspice voltage sources with
independent two-junction equations. The second mode includes finite
forward and reverse Early voltages (32 V and 8 V), with no high
injection, series resistance, charge storage or self-heating. The
[Mélange Gummel–Poon notes](https://github.com/hal0zer0/melange/blob/main/docs/aidocs/GUMMEL_POON.md)
are a separate implementation reference, not the oracle or a source of
fitted parameters for this study. No third-party code was executed.

| Check | No Early voltage | Finite Early voltages |
| --- | ---: | ---: |
| Largest terminal-current discrepancy | 62.61 nA | 59.60 nA |
| Largest native sum of three terminal currents | 20.01 fA | 20.01 fA |
| Peak error after omitting reverse junction | 8.903 mA | 8.162 mA |
| Peak error with wrong Early-voltage mode | 0.709 mA | 0.709 mA |

The declared per-terminal bound is 100 pA + 20 ppm of that native
current. The worst scaled residual was below 0.49 in both modes.
This is an electrical DC check, not a transient, a runtime budget,
a physical calibration, an imported third-party circuit or an
implementation of BJT conversion in Studio.

Repeat with `python -m scripts.check_owned_bjt_static`.
