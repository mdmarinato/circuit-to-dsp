# Frozen second-holdout common-rate and horizon predictions

The [preregistered new cohort](native-guard-horizon-holdout-preregister-2026-12-31.md)
produced all 280 nominal and physical guard predictions without
selected compiled response measurements. Independent ngspice
mapping references replay exactly. The original physical guard
passes 262/280 observations; 114/280 meet both nominal eligibility
and the guard. Eleven decks (30 observations) have a common
feasible pair. The nominal-only selector would choose pairs
for all thirteen, but the new intersection explicitly refuses the
slow RC and narrow low RLC (five observations) before compilation.

| Deck | First feasible pair | Frozen impulse horizon |
| --- | --- | ---: |
| RC low | 192 kHz ordinary | 16384 |
| RC middle | 192 kHz ordinary | 8192 |
| RC high | 192 kHz prewarp | 8192 |
| RC slow | No common feasible pair | — |
| RLC low broad | 384 kHz ordinary | 8192 |
| RLC low moderate | 384 kHz ordinary | 16384 |
| RLC low narrow | No common feasible pair | — |
| RLC middle broad | 384 kHz ordinary | 8192 |
| RLC middle moderate | 384 kHz ordinary | 8192 |
| RLC middle narrow | 384 kHz ordinary | 8192 |
| RLC high broad | 384 kHz ordinary | 8192 |
| RLC high moderate | 384 kHz prewarp | 8192 |
| RLC high narrow | 384 kHz prewarp | 8192 |

RC low and low moderate RLC have predicted required horizons
10842 and 15039 base samples respectively and choose 16384 before
actual capture. No selected estimate exceeds 32768. Both original
8192-horizon results and the five explicitly longer observations
must remain separate. These are predictions, not passes.

The two complete prediction plans are byte-identical (553863 bytes),
SHA256 `2c84acf5972c22044349cd9226247bc013766d9a9640888616ce71b46cd19d96`.
Three focused controls verify new component identity, bounded horizon,
ordered intersection and no fallback. Reproduce:

```sh
python -m scripts.plan_native_guard_horizon_holdout --out /path/to/plan.json
```

The next actual measurement uses this exact frozen SHA. It may
not substitute a rate, mapping, filter or horizon based on an output
result, nor compile either guard-refused deck.
