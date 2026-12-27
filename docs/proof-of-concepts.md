# Playable proofs of concept

A proof of concept is one focused instrument, effect or bench. It should
explain its signal path, expose only controls that have an auditable model,
and open without sending audio or starting playback by itself. It is not a
second Studio or a claim that an arbitrary board can be recreated.

| Slot | Scope | Current evidence and next gate |
| --- | --- | --- |
| **POC-00 · Monotron Delay** | [Standalone behavioral player](https://circuit2dsp.mdmarinato.dpdns.org/references/poc-00) · [reference and limitations](references.md#monotron-scope). | Existing public proof. The source archive distributes `poc-00.html` separately; the deployed route does not imply hardware parity. Do not replace this asset or route when starting another proof. |
| **POC-01 · BMC011 Wave Animator** | [Local proof panel](../web/references/poc-01.html) · [nominal Linux plugin](bmc011.md#nominal-out-plugin-local-linux-preview). | Three timing pots, five raw-voltage probes and explicit IN/OUT listening through a quiet, DC-filtered monitor. It uses the same Studio model and a local mono PCM16 WAV at 48 kHz, up to 10 seconds. LFO probes are visual only. The separate native plugin remains fixed OUT and fixed nominal settings. POC-01 is in the preview source, not deployed. |
| **POC-02 · unassigned** | Reserve for the next demonstration that answers a different technical question. | One option on the [scout bench](exploratory-source-bench.md) is a preamp that must pass independent DC and signal checks before becoming an interactive drive example. A planned or inspection-only case does not receive a player link. |

Keep the main [Studio library](controls.md) for selecting and inspecting
circuits, including cases without a dedicated proof. A proof page should
have a clear back path, one useful test action, and a link to the exact
evidence and limitations. Share interaction conventions and trusted runtime
logic, not a generic instrument skin. Give each proof its own visual identity
based on the actual equipment and the function being demonstrated.

## Equipment references and panel art

- Prefer a verified front-panel photograph when its terms permit editing and
  redistribution. Record the model or revision, source, photographer or rights
  holder, license and attribution, and any edits. Do not treat a board photo,
  drilling template or similar-looking variant as a verified front panel.
- A permission-cleared photo can be a local, optimized backdrop; do not rebuild
  the enclosure. Layer real, labeled controls over the relevant regions. Keep
  labels, current values, focus and keyboard operation available without the
  image, and reflow to a plain control bank on narrow screens rather than
  relying on tiny hotspots. No remote image request on page load.
- When the image cannot be reused, link to its source and use an original
  control layout inspired by the equipment. Do not include inactive replica
  controls or imply the interface reproduces unavailable hardware behavior.
- For POC-01 the [Barton front-panel photograph](https://www.bartonmusicalcircuits.com/saw/pic.jpg)
  and [drilling guide](https://www.bartonmusicalcircuits.com/saw/drill.jpg)
  document the three-pot stack. They are reference links, not bundled assets;
  redistribution and modification rights for the photograph were not verified.

## Open the local panel

Extract the checked-out source and open `web/references/poc-01.html`
with its adjacent assets, or run the local Python service and visit
`http://127.0.0.1:3000/references/poc-01`. Choose a compatible audio
file from your computer; it is not uploaded. Drag a knob, tap its outer
arc, or focus it and use the arrow keys. Select a probe to inspect a
voltage envelope. Changing probe or pot stops the
monitor and resets the modeled state for the next audition. The
filtered playback and raw-voltage view intentionally have different
purposes. This reports the behavior of a software model, not the output
of a physical board.
