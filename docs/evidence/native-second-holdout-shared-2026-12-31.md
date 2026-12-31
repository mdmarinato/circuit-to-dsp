# Shared second holdout and sustained amplitude stress

The [preregistered shared sustained study](native-second-holdout-shared-preregister-2026-12-31.md)
uses all 11 feasible novel decks and retains the five guarded
observations across two uncompiled decks. Both shared strategies
exactly reproduce all 65 scalar original/extended lane-stimulus
witnesses and the compiled J/C/S identities, including all
historical gate decisions and oriented-conservation and perturbation
receipts. The two new sustained stimuli give 60 additional
lane-stimulus comparisons per strategy. Actual shared and freshly
compiled scalar A/D/E/raw binary32 bit hashes agree for all 120
new comparisons. All 250 permutation, sign, bit corruption and
independent replay witnesses agree, as do partition and fresh
state. No previous scalar decisions change.

| Diagnostic qualification | All baseline | Nyq1 C / baseline R,L |
| --- | ---: | ---: |
| Original horizon (35 observations) | 26/35 | 27/35 |
| Selected horizon (35 observations) | 28/35 | 30/35 |
| New sustained lane/stimuli (30 lanes x two amplitudes) | 58/60 | 58/60 |
| New sustained deck/stimuli (11 decks x two amplitudes) | 21/22 | 21/22 |

**New refusals:** at amplitude 0.8, both policies exceed the
unchanged absolute 1e-7 V/V limit on the high narrow prewarped
RLC C and L lanes. Maximum native-to-C/S waveform deviations
are 1.139744e-7 and 1.151540e-7 for the baseline capacitor and
inductor respectively. Nyq1 improves the capacitor to 1.123316e-7
but still refuses. The inductor is unchanged. All coherent
gain/phase checks still pass (0.8 and 0.08); the smaller amplitude
passes all lanes. Do not treat relative coherence or exact scalar
sharing as an absolute waveform pass. The old short and selected
horizon results remain distinct from these additional stimuli.

New Decimal70/90 independent references converge exactly;
largest S-vs-D deviation is 4.510e-10 V/V. Maxima among accepted
sustained waveform comparisons are 5.725e-8 baseline and
6.207e-8 policy. Across all sustained comparisons the maximum
coherent gain/phase errors versus C/S are 0.000547939 dB/
0.007030816 degrees baseline and 0.000253308 dB/
0.002047279 degrees policy. The lowest sustained reset control
is 0.003897 V/V; all 46 oriented sums and resistance perturbation
controls per strategy pass with the same bounds. The largest
native sum uses 0.533 of its allowance (policy).

For each strategy on the actual primary stimulus workload,
scalar state updates total 7,325,696 versus 2,589,696 for the
shared state (64.65% fewer), and structural FIR multiplications
939,742,208 versus 635,990,784 (32.32% fewer). These are equal
work counts, not real-time or CPU performance guarantees.

Next isolate actual pre-output binary64 versus final binary32
quantization and stable-reference residuals at the two refusing
sustained waveforms, retaining all refusals and the absolute gate.
This study does not establish arbitrary amplitudes, DAW,
hardware or product admission. Two complete actual reports are byte-identical (817210 bytes), SHA256
`ec72f6e75b22924af7f202ddd8298bb4c49f956ea351d672ed181437937c6b8b`.
Twelve focused tests pass.

```sh
python -m scripts.check_native_second_holdout_shared \
 --plan /path/to/exact-149-plan.json --prior /path/to/exact-150-report.json
```
