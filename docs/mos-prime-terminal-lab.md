# Offline D′/S′ series-terminal and overlap gate

The bounded typed `circuit2vult.mos_prime` fixture models one NMOS with
explicit external driver and return resistors, internal RD/RS,
an ideal forward Level-1 channel, and one declared effective overlap
capacitor between **intrinsic D′** and the imposed gate. Source/body
geometry and all voltages are fixed by the typed circuit; the body
is held at 0 V. The channel has no body effect, reverse conduction,
junction or other intrinsic capacitances, or physical startup claims.
The calculator never executes SPICE, reads or writes files, or exposes
a product conversion path.

A nested bounded solve first enforces the algebraic S′ balance, then
enforces the implicit D′ balance with conservative opposite gate
and drain charge. With RD=0, D equals D′; with RS=0, S equals S′.
The fixture uses 650 Ω RD and 270 Ω RS, external 220 Ω and 120 Ω
resistors, and 180 pF effective Cgd. The prescribed gate ramp and
declared DC supply give two transitions within the forward-channel
drain domain. Steps leaving that domain are refused, not clipped.

The independent authored ngspice **split deck** puts explicit resistors
between named D/D′ and S/S′ and a capacitor between D′ and gate.
Its **native MOS1 control** instead declares RD/RS and CGDO per width
with literal device geometry; the live internal saved differential
voltages give S′ = gate − Vgs and D′ = S′ + Vds. All four
terminal nodes agree within 11 nV between these two references.
For native RD=RS=0, saved internal differential probes match the
external probes within two binary64 ULPs of their larger magnitude
(at least a 1 V scale, and verified within the 3.6 V rail). At full
ngspice print precision the drain probes differ by at most one ULP
(4.44e-16 V) through independent evaluation paths. The typed solver's
zero-resistance node aliases remain exact.
No GPL source code was copied. Reference SHA-256:
- split: `e6beef8b495c8db176deaccc3f057cef393dbf7843513460e53b1d12d9163daa`
- native: `350a0477dfb42b98cf63673cdd749640bae6f961144fb0aad99ee0b8b228ac64`

| Time step | D′ peak error | S′ peak error | External D | External S |
| --- | ---: | ---: | ---: | ---: |
| 2 ns | 0.504 mV | 3.98 µV | 0.128 mV | 1.23 µV |
| 1 ns | 0.253 mV | 2.00 µV | 0.064 mV | 0.614 µV |

Both pass the fixed ≤2 mV node gate. At both steps, peak drain, gate,
and source-current differences are below 0.59 µA, and each KCL
residual is below 1.0e-14 A. Gate and D′ step charges sum to zero.
The independent source-current integral reaching 2.5 µs is −308.350 pC;
peak difference for this nonzero charge checkpoint is under 0.004 pC.
Swapping the two internal resistors changes D′ by 0.777 V; moving Cgd
to external D changes D′ by 0.180 V. Both exceed 10× the fixed
node gate. These are authored model falsifiers, not hardware results.

```sh
PYTHONPATH=tests:. python -m unittest test_mos_prime
```

This gated result does not establish the full device dynamics or the
original pinned CD4049 startup with body-current conduction,
reverse-bias and forward junction charge, or drain rail excursions.
No production, app, upload, export, audio, or remote behavior changes.
