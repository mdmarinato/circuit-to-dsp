# BMC086 diode high-pass VCF: original source intake

The [author's project page](https://www.bartonmusicalcircuits.com/diodehp/index.html)
links the six-page
[construction document](https://www.bartonmusicalcircuits.com/diodehp/documentation.pdf).
CP772 pins both exact source hashes. No original artwork or
demonstration audio is redistributed.

The page-2 drawing contains four eight-diode columns (32 1N4148),
four 0.047 µF series capacitors and four unity buffers, an
inverting audio input sum with 470 kΩ inputs and 100 kΩ / 100 pF
feedback, a C100K resonance potentiometer, and a separate
10 µF-coupled final inverting 100 kΩ/470 kΩ section with
1 kΩ output resistor. The cutoff is a 100 kΩ/100 kΩ summing
network with 22 kΩ feedback, followed by a 100 kΩ/100 kΩ
inverter imposing opposite diode-column end voltages.
Two TL074 packages are specified, but duplicate unit pin
numbers alone do not identify the original package assignments.

Three original source limits are explicit:

* The project page describes compatibility with ±12/±15 V;
  the parts-list note says ±15 V was untested and offers
  120 kΩ or 150 kΩ FREQ-wiper resistor options. Neither is
  selected as an actual fitted value.
* The usage prose refers to two cutoff CV inputs, while the
  schematic shows one CVIN wirepad and the BOM specifies
  only three jacks (audio in, CV in, out).
* The prose calls the audio input AC coupled; the original
  entry wirepad goes directly through 470 kΩ to the first
  summing amplifier with no series capacitor drawn there.
  Later coupling capacitors do not establish DC blocking at
  the entry amplifier itself.

Actual PDF graph/convert return HTTP 422 and page-2 review
returns HTTP 200 with `needs_review`. The recorded case is not
a complete native netlist, playable hardware clone, or
physical measurement. The RF/analog source limits and optional
construction alternatives remain separate.

CP773: actual isolated entry sum using the original direct 470 kΩ
input resistor, 470 kΩ forced resonance return, 100 kΩ/100 pF
parallel feedback and loaded C100K divider connected to an
independently imposed **pre-series-resistor** output. Four
normalized input/return drives, four electrical fractions, three
source impedances and eight frequencies give 384/384 ideal finite-
gain ngspice AC comparisons. Twelve separate DC conditions match,
including a +1 V direct entry yielding −0.21276595 V at the first
amplifier. This supports the visible DC entry connectivity, not
a claim of DC transmission through the downstream series caps.
Omitting the feedback capacitor changes the response by
0.1665 V/V at 20 kHz. Actual C-pot taper, TL074 physical behavior
and the real closed resonance loop remain unresolved.
