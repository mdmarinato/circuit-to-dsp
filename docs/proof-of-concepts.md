# Playable proofs of concept

A proof of concept is one focused instrument, effect or bench. It should
explain its signal path, expose only controls that have an auditable model,
and open without sending audio or starting playback by itself. It is not a
second Studio or a claim that an arbitrary board can be recreated.

| Slot | Scope | Current evidence and next gate |
| --- | --- | --- |
| **POC-00 · Monotron Delay** | [Standalone behavioral player](https://circuit2dsp.mdmarinato.dpdns.org/references/poc-00) · [reference and limitations](references.md#monotron-scope). | Existing public proof. The source archive distributes `poc-00.html` separately; the deployed route does not imply hardware parity. Do not replace this asset or route when starting another proof. |
| **POC-01 · BMC011 Waveform Animator** | Candidate focused panel for the existing OUT and three documented LFO controls. | [Nominal model and local plugin](bmc011.md#nominal-out-plugin-local-linux-preview) are software-verified. Before assigning a public player URL, qualify the panel's input handling, comparison against the same model and control range, clear monitor/DC behavior, selection recovery, and the exact fixed-OUT plugin handoff. The current plugin does **not** expose live LFO parameters. No proof page has been published. |
| **POC-02 · unassigned** | Reserve for the next demonstration that answers a different technical question. | One option on the [scout bench](exploratory-source-bench.md) is a preamp that must pass independent DC and signal checks before becoming an interactive drive example. A planned or inspection-only case does not receive a player link. |

Keep the main [Studio library](controls.md) for selecting and inspecting
circuits, including cases without a dedicated proof. A proof page should
have a clear back path, one useful test action, and a link to the exact
evidence and limitations. Use the same palette and interaction conventions;
share trusted runtime logic rather than duplicating an emulator.
