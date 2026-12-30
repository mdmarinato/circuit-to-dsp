# Separate offline R/L/C cross-audit and direct current probes

[Roadmap](../roadmap.md) · [Inductor-current reduction](experimental-mna-inductor-states-2026-12-30.md) · [R/C receipt](experimental-mna-cli-receipt-2026-12-30.md)

Base checkpoint: `71aabc0b09cdb1b706b73d114b1ef99364d8a797`.

An explicit standalone option now audits bounded fixed R/L/C text
graphs with 1–2 energy-storage elements, at least one inductor,
12 or fewer parts and 10 or fewer simple nodes. It requires the
existing checked product export in a temporary private directory,
then compares the same graph against experimental MNA kernels.
The original R/C-only default, frozen R/C corpus and product
`--mna-audit` gate are unchanged.

```bash
python -m scripts.check_mna_reduction examples/series_rlc.cir --rlc
```

The native ngspice AC helper now accepts explicit inductor names
and records the current directly via `i(lname)` in the same solve
as the voltage probes. In the receipt, positive current follows the
inductor's first terminal to its second. Voltage errors are V/V;
current errors are A/V and have a separate absolute threshold of
2e-10 A/V (relative tolerance 1e-7). The existing voltage-only
native API remains backward compatible. Arbitrary SPICE vector
expressions are refused.

Five existing RL/RLC examples passed this standalone audit, including
all 18 declared voltage/current probes at seven bilinear-mapped AC
frequencies. Measured maxima:

| Example | Probes | Voltage error (V/V) | Direct ngspice current error (A/V) |
| --- | ---: | ---: | ---: |
| Loaded RL | 3 | 5.29e-10 | 5.29e-12 |
| Series RLC low pass | 4 | 3.69e-9 | 4.63e-13 |
| Series RLC band pass | 4 | 4.99e-9 | 4.63e-13 |
| Series RLC high pass | 4 | 4.50e-9 | 4.63e-13 |
| Parallel resonator | 3 | 4.80e-10 | 5.21e-12 |

Five focused tests cover the five-example sweep, native current sign
after terminal reversal, rejection of injected vector expressions,
scope separation, read-only CLI behavior and a current-only compiled
mutation. The latter deliberately zeroes the inductor-current kernel;
the product output and node-voltage probes still pass but the audit
fails, showing why output alone is insufficient.

```sh
python -m unittest discover -s tests -p test_mna_rlc_audit.py -v
```

No import scope or product release changes. This is an opt-in offline
ideal linear implementation cross-audit, with compiled JS and native
ngspice, not physical, DAW, browser or diagram-recognition evidence.
