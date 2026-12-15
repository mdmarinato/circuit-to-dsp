# Studio upload audit

The initial audit used Chromium 156.0.8078.79 with the Python service at 320, 390, 768, and 1280 px. It covered the default example, a vector RC PDF, and an open-pin high-pass scan. The upload control was activated by keyboard and Playwright supplied the fixtures.

| Finding | Observation | Fix |
| --- | --- | --- |
| Overflow at 320 px | The example picker increased the scrollable width to 345 px. Other tested viewports matched their expected widths. | Constrain the picker and review report field. The Studio test checks reflow with review open and closed. |
| Review action far from the upload message | The scan needed review while focus stayed at the upload control. The review section opened with Enter after it received focus. | Place **Open Manual review** beside the status and move focus to the review section on activation. |
| Pointer-only probe | SVG nodes required a click. | Provide a native node selector and keyboard selection in the diagram, synchronized with pointer selection. |
| Oscilloscope overlap | The canvas was positioned over the diagram. | Place the scope below the diagram and label both signals. |

## Prototype integration

The [Studio](../../web/circuit-studio.html) incorporates the graphite palette, visible focus, higher contrast for selected controls, and accessible tabs navigated with arrow keys, Home, and End. The diagram provides a text description of connections. Select a node in the diagram with an arrow key and Enter or Space. One node is in the Tab order, and the native picker provides an equivalent interaction.

The upload panel identifies the file, checks the 10 MB limit and incompatible formats, and offers actions based on the result. It shows indeterminate progress while the service is processing. The browser aborts canceled requests and ignores stale responses. Processing already started on the server can continue. The scan form accepts typed coordinates for the region and anchors.

Chromium coverage includes keyboard activation, upload cancellation, oversized and incompatible files, direct access to review, and reflow at 320 px. The required axe run covers the initial Studio, active comparison, manual review, unresolved scan value, BMC011 record, library dialog, oscillator outputs and switched RC ladder. Physical-device touch, camera capture, screen readers, 400% zoom, and remaining WCAG criteria need separate evaluation. [Assistive testing protocol](../physical-validation.md)

In a scan review with an unresolved value, **Go to next label** focuses the first incomplete or invalid field and the status names it. Repeated OCR readings for the same coordinates share an inspection button. The Chromium test checks keyboard focus, narrow-screen reflow, and the export gate after an edit. The axe check covers the proposal form with an unresolved value and its touch targets.
