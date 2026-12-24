# Scout queue: new evidence for modeling and emulation

These three sources add independent bench ideas without changing the eight
registered crawler inputs, the shipped Studio library or the BMC011 work.
The [scout records](../database/exploratory-schematic-cases.json) carry pinned
source paths, known hashes, rights boundaries, a positive probe and a
deliberate falsifier per case.

```sh
python scripts/check_schematic_test_cases.py --exploratory
python scripts/check_schematic_test_cases.py --exploratory --source circuit-codex --json
```

| Priority | Candidate | Add to the bench | Pass and fail controls |
| --- | --- | --- | --- |
| 1 | Circuit Codex 5F1 | A native schematic, SPICE reference and a published nominal voltage chart for a tube preamp. | Compare named DC points under recorded conditions. Reject a missing model. Increase the dropper value in an isolated negative deck and verify B+3 falls and the chart gate fails. DC agreement is not a playable plugin or a hardware measurement. |
| 2 | Windfisch analog VCO | Legacy KiCad plus an independent CV-to-pitch sweep of a documented build. | Reconcile board, transistors and load, then measure the signed log-frequency slope on held-out points. Inverting CV polarity must fail. Do not silently substitute the vendor model or assume the measured transistor case matches the design. |
| 3 | Mutable Instruments Plaits | Firmware and DSP core with an upstream host test path. | Use a fixed seed, reset and selected mode for an isolated trigger; compare OUT and AUX separately. An omitted trigger or swapped outputs must fail. This is a firmware-model route, not synthesis of missing firmware or analog board validation. |

**Status:** public repository trees and named source files were inspected.
No new DSP tests, builds, licensed audio, assets or hardware measurements
from this lane were added. The listed tests are a queue, not results.
Track the circuit, model, firmware and test-runner permissions separately.
