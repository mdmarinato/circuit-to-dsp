# Shared exact-bit output policy

The [preregistered shared policy](native-shared-bits-policy-preregister-2026-12-31.md)
executed the shared physical Vult tuple and native causal host over
all 26 measurable decks, including ordinary and prewarped mappings.
The two guarded decks (five observations) remain uncompiled. Both
baseline and fixed Nyq1-on-C strategies reproduce all 70 scalar
observations on both original stimuli, plus six separate extended
impulses: 146 lane/stimulus witnesses per strategy, 292 total.

For each lane, the historical decimal scalar, binary64 pre-output,
exact widened binary32 and actual little-endian bit hashes all match
the respective scalar report exactly. The independent output
quantizer replay agrees bit-for-bit; all 292 lane permutations,
single-sample sign and least-significant-bit mutations are rejected.
All compiled shared candidate JS and scalar original/stable
reference hashes match; all scalar reset witnesses and shared
conservation receipts reproduce exactly. The smallest exact-bit
reset negative is 0.018581 V/V, well above the 1e-6 control threshold.
Partition and fresh-state traces are exact.

| Per-observation/deck disposition | Baseline | Fixed policy |
| --- | ---: | ---: |
| Original-horizon observations (including 5 guarded) | 67/75 | 67/75 |
| Original-horizon decks (including 2 guarded) | 25/28 | 25/28 |
| Extended impulses (separate) | 5/6 | 6/6 |
| Extended decks (separate) | 1/2 | 2/2 |

No scalar decision changes. In particular the low moderate original
short-horizon refusals remain; the separately extended results are
not substituted for them. Every original shared trace is exact even
when a scalar gate previously refused.

For each strategy, counting the same two primary stimuli and six
extended impulse lane observations, separate scalar kernels require
7,520,256 high-rate physical state updates; the actual shared
kernel-call witness counts 2,637,824 (64.92% fewer). Across this same
frame-weighted workload, the structural FIR multiplication count
is 964,706,304 separate versus 651,558,912 shared (32.46% fewer).
These are equal-workload operation counts, not measured runtime or
real-time deadline guarantees.

The ordinary shared source generator keeps its existing source
identity; the new explicit prewarp selection requires equal scalar
recurrence prefixes, memory and updates across lanes, with no
product path changes. Next verify the policy in actual raw CLAP/VST3
fan-out callbacks. Cluster selection and original short-horizon
refusals remain separate from new holdouts and hardware/DAW claims.

Two complete actual reports were byte-identical (529706 bytes), SHA256
`805546ef175837394b2e1849405429ec49939d4e4beaff83928636e18907d28c`.
13 focused tests passed (four new shared bit policy, five wider
exact-bit policy and four earlier shared observation tests). Reproduce:

```sh
python -m scripts.check_native_shared_bits_policy \
  --development /path/to/exact-checkpoint-122-report.json \
  --reference /path/to/exact-checkpoint-127-report.json \
  --old /path/to/exact-checkpoint-133-report.json \
  --tail /path/to/exact-checkpoint-135-report.json \
  --bits /path/to/exact-checkpoint-141-report.json \
  --wider /path/to/exact-checkpoint-143-report.json
```
