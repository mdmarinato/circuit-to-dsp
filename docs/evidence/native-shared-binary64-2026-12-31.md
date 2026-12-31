# Shared raw binary64 and existing ABI capability

The [preregistered shared64 comparison](native-shared-binary64-preregister-2026-12-31.md)
measures every previously frozen 91 scalar lane-stimuli across the four
feasible decks. All actual shared-array binary64 return bits exactly
match the scalar raw output and prior pre-output witness, including
all original/extended and six new sustained amplitudes. All shared
candidate JS and independent stable/original reference hashes,
numeric/precision outcomes, partition/fresh/reset, lane permutation,
bit mutation and 12 extended-prefix witnesses agree exactly.
All 33 oriented conservation and resistance perturbation controls
reproduce the complete scalar receipts.

No scalar qualification changes. In particular 64/66 sustained lanes
and 23/24 sustained deck-stimuli qualify; both low moderate amplitude
2.0 precision refusals and its three original short impulse refusals
remain. Selected-horizon 11/11 and separately extended 3/3 remain
qualified. All actual output transport is binary64; internal circuit
state, input and high-rate residues remain the same binary32 path.

For the identical primary workload, the scalar state-update count
is 5,984,256, the actual shared call count 2,087,936 (65.11% fewer).
Structural FIR multiplication counts are 767,620,608 separate and
517,734,144 shared (32.55% fewer). These are work counts only.

## Actual existing plugin precision capability

The separate capability query loads the six exact previously built
owned binary32 diagnostic binaries, verifies all source/artifact
receipts against checkpoint 147 and the pinned DPF revision
4238e1c7f0351bbe488d79f0899c540543ac7583, then queries the real
plugin API without making any unsupported process call.

| Existing owned module | CLAP input/output flags | VST3 sample32 | VST3 sample64 |
| --- | --- | --- | --- |
| rc:0 | 1 / 1 (64-bit flag absent) | code 0 supported | code 3 unsupported |
| High moderate holdout RLC | 1 / 1 (64-bit flag absent) | code 0 supported | code 3 unsupported |
| Low moderate holdout RLC | 1 / 1 (64-bit flag absent) | code 0 supported | code 3 unsupported |

Thus none of these existing DPF modules advertises 64-bit audio
buffers. Do not pass unsupported 64-bit buffers to them, or infer
capability from the standalone diagnostic. The previous 32-bit
raw ABI evidence is unchanged. A separate owned direct CLAP module
can expose and independently prove the 64-bit buffer contract
without changing the pinned DPF or existing production profiles.
VST3 remains unsupported on the measured existing modules.

Two independently compiled actual capability reports are
byte-identical, SHA256
`18da436ee83b1461b968fb4098fa297d49b6a892f47818e697e0a33a68987966`.
Two complete shared64 reports are byte-identical (168316 bytes), SHA256
`13f3c96e01177bb667b6c4aebeec3bfd64c34c36130d652f9ddba6981ed3f505`.
Eleven focused tests pass. Reproduce:

```sh
python -m scripts.check_native_shared_binary64 \
 --plan /path/to/exact-149-plan.json --prior /path/to/exact-162-report.json
python -m scripts.check_native_64bit_capability --dpf /path/to/pinned/dpf \
 --root /path/to/owned-147-build --prior /path/to/exact-147-report.json
```
