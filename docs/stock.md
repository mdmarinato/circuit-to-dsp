# Find circuits for the parts you have

[Circuit2DSP](../README.md) · [Import guide](import.md)

In server-backed Studio, open **Circuit library → Parts planner**. Paste a list or append a CSV or TXT file. Try this inventory and choose **Compare stock**.

```csv
type,value,qty
R,10k,1
C,0.1uF,1
```

Both the RC low-pass and RC high-pass models use one 10 kΩ resistor and one 100 nF capacitor. Open either result to try its simulation. Studio checks each circuit independently, so building both at once would require a second set of parts.

## Enter or photograph a list

Use one row per part value. Separate fields with spaces, commas or semicolons. The header is optional.

- Use `R` for resistors, `VR` for potentiometers, `C` for capacitors and `L` for inductors. Use `IC TL074 3` or `D 1N4148 3` for chips and diodes. Model names match case-insensitively but suffixes must agree.
- Keep the value in one field. Use a decimal point, `meg` for mega and `m` for milli. Studio adds quantities for equivalent values of the same type, such as `100nF` and `0.1uF`.
- Enter a whole quantity from 1 to 999999. Appending the same list twice doubles the counts.

For a printed list, upload a cropped PNG or JPEG up to 16 megapixels. Tesseract reads text on the Studio server. Check the draft against the photo, especially decimal points, unit prefixes and quantities, before choosing **Compare stock**. Photos of loose parts and resistor color bands are unsupported.

For private inventories, [run Studio locally](install.md#run-locally). Comparison sends the list to the server. Download a TXT copy before reloading or closing the page to keep your edits.

## Read the results

Check the missing quantities and any notes before buying parts. The [BMC011](bmc011.md) list includes all three cells and excludes the test probe. Power and connectors need separate checks. The relaxation oscillator uses a 100 kΩ potentiometer set to 99.5 kΩ in series with a 1 kΩ resistor. Check both op-amp channels and the 5 V supply separately. The Monotron Delay entry covers one modeled branch, including its load. References without a parts list cannot establish a match.

A match covers nominal values and quantities. Verify tolerances, ratings, packages, power and wiring against the original schematic before building. Opening a simulation uses the library model and provides no hardware measurements.
