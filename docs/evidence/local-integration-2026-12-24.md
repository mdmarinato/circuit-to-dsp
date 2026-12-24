# Integrated local evidence, 2026-12-24

This integration puts four opt-in evidence lanes on one reproducible
review tree. It does not replace the frozen Chromium candidate (base
tree `a5c5b423a04b852a2cd7dd98a502f78cfcf93467`) and it was not pushed.
The independently tested source tree before this documentation was
`c17b87fedc842f7242f8ea16928541af648e2176`.

| Lane | Result here | Decision boundary |
| --- | --- | --- |
| [Loaded RC capture and reconstruction](gate6-owned-rc-bench.md) | 13 Python tests; numeric ramp, delay and load controls | No independently acquired voltage capture |
| [PDF hotspot engines](pdf-cross-engine-2026-12-24.md) and [EuroPi](pdf-europi-holdout.md) | Nine Python tests; eight real PDF reports byte-identical to the two receipts | No electrical graph, kpv, or complete holdout |
| [T-feedback native comparison](../owned-t-feedback.md) | C++ numeric comparison and deliberate incorrect-reset control; matching native receipt | No plugin, DAW or physical confirmation |
| [VST3 teardown](vst3-teardown-lifecycle-2026-12-24.md) | 32 balanced lifecycles, two distinct expected reference warnings | No change to the plugin implementation; not a DAW result |
| Studio and comparison flow | Six import-preservation and three playback-control tests under Node | Not the exact Factory Chromium suite |

On the same checkout, run the focused tests from the repository root:

```sh
PYTHONPATH=.:tests python -m unittest -v test_gate6_step_response \
  test_gate6_scope_step test_gate6_scope_csv test_pdf_field_compare
make studio-import-check comparison-playback-check
python -m scripts.check_gate6_rc_rehearsal
python -m scripts.check_t_feedback_native
```

Use the linked individual recipes for the pinned input PDFs and trusted
VST3 artifact; those bytes are not part of this repository. The loaded
RC and T-feedback output JSON respectively retained SHA-256
`f19c415fa5425c7bddca9e3de19e35c48450ec5b9a2e95e6922064d22b3d182a`
and `7efa647270c6f5df00a5f54ec5f837a7089082e7d10e0bd0fcf0b7b642ee0510`.

No new Firefox, Chromium, cross-platform DAW, hardware, publication,
or deployment qualification is established by this integration. The local
5/10 and previous public preview 4/10 serve different revisions.
