# Find circuits for the parts you have

[Circuit2DSP](../README.md) · [Import guide](import.md)

In server-backed Studio, open **Circuit library → Parts planner**. Paste a list or append a CSV or TXT file. Try this inventory and choose **Compare stock**.

```csv
type,value,qty
R,10k,1
C,0.1uF,1
```

Both the RC low-pass and RC high-pass models use one 10 kΩ resistor and one 100 nF capacitor. Open either result to try its simulation. Studio checks each circuit independently, so building both at once would require a second set of parts.

## Import a photo inventory from a vision assistant

Download the [portable skill](../skills/circuit2dsp-stock/SKILL.md) in Parts planner. Install it in a compatible assistant or paste the Markdown instructions into a vision chat with your photos. Check the provider's privacy settings before sharing images. Ask for `parts.csv`. If the assistant only returns text, copy the CSV block without the fences.

Drop the CSV onto server-backed Studio or select it from the file picker. The planner shows the filename, quantities and table as imported. Review the editable list before comparison. The preview stays in the browser until comparison. Use **Clear list** before importing a replacement to avoid counting the same parts twice. No inventory database is required.

## Enter or photograph a list

Use one row per part value. Separate fields with spaces, commas or semicolons. The header is optional.

- Use `R` for resistors, `VR` for potentiometers, `C` for capacitors and `L` for inductors. Use `IC TL074 3` or `D 1N4148 3` for chips and diodes. Model names match case-insensitively but suffixes must agree.
- Keep the value in one field. Use a decimal point, `meg` for mega and `m` for milli. Studio adds quantities for equivalent values of the same type, such as `100nF` and `0.1uF`.
- Enter a whole quantity from 1 to 999999. Appending the same list twice doubles the counts.

For a printed list, upload a cropped PNG or JPEG up to 10 MB and 16 megapixels. Tesseract reads text on the Studio server. Check the draft against the photo, especially decimal points, unit prefixes and quantities, before choosing **Compare stock**.

## Identify a loose part

1. Open **Identify a part** in **Parts planner**. Choose the mode that matches the part. The same printed code can mean different things on different components.
2. Photograph one part on a plain background in diffuse daylight. Keep the body horizontal, with all bands or the full marking in focus. Avoid glare and colored light. Choose a JPEG or PNG up to 10 MB and 16 megapixels.
3. Drag to crop the preview or rotate it in 90° steps. Only the displayed crop is sent when you select **Read part**. Compare the suggestions with the original part using the checks below. If the marking is unclear, retake the photo or enter a verified value manually.
4. Select **Use reading** to append one editable row. Check the type, value and quantity before choosing **Compare stock**. The planner cannot count a pile of components.

| Mode | What to check |
| --- | --- |
| Resistor bands | Check both reading directions and the tolerance band. Shadows can make brown look black. Confirm uncertain values with a meter. |
| IC or diode | Verify the full model and suffix against the datasheet. A date or lot code can resemble a part number. |
| SMD resistor | A standard three-digit `104` resistor is 100 kΩ. Check the multiplier and any decimal marker. |
| Capacitor | A standard three-digit `104` capacitor is 100 nF. Check the voltage rating and polarity separately. |

Synthetic images exercise the reader under controlled conditions. They do not establish accuracy on real photos. A suggested reading cannot verify a component's identity, condition or electrical performance.

## Privacy and setup

Photo reading sends the image to the Studio server. Comparison sends the edited list. For private inventories, [run Studio locally](install.md#run-locally) and crop out unrelated details. Install the Python dependencies and Tesseract with English language data for text recognition. Download a TXT copy before reloading or closing the page to keep your edits.

## Read the results

Check the missing quantities and any notes before buying parts. The [BMC011](bmc011.md) list includes all three cells and excludes the test probe. Power and connectors need separate checks. The relaxation oscillator uses a 100 kΩ potentiometer set to 99.5 kΩ in series with a 1 kΩ resistor. Check both op-amp channels and the 5 V supply separately. The Monotron Delay entry covers one modeled branch, including its load. References without a parts list cannot establish a match.

A match covers nominal values and quantities. Verify tolerances, ratings, packages, power and wiring against the original schematic before building. Opening a simulation uses the library model and provides no hardware measurements.

## Check the reader against private photos

Keep a UTF-8 manifest and its cropped photos together outside the checkout. Use relative paths. Set the label independently from the reader, using a verified part number or a meter where appropriate. Leave both final fields empty for a negative control that should produce no reading.

```csv
path,mode,kind,value
bands.jpg,bands,R,10k
chip.png,chip,IC,TL074
diode.png,chip,D,1N4148
resistor.jpg,smd,R,4.7k
capacitor.jpg,capacitor,C,100n
blank.png,bands,,
```

Run `python3 scripts/check_stock_photos.py /path/to/labels.csv` locally. This evaluation manifest is separate from the three-column inventory import. The command reports aggregate counts overall and by mode. A unique matching value counts as correct. Multiple distinct readings count as ambiguous even if one matches. A positive label without a reading counts as an abstention. A suggestion on a negative control counts as a false positive. An unreadable file or unavailable OCR stops evaluation.

Keep photos of the same physical part in one set. Reserve a separate set of parts and lighting conditions for the final check. Compare revisions on the same held-out photos and inspect wrong readings separately from abstentions. Synthetic tests alone cannot estimate real-world accuracy.
