# BMC069 Gate to Trigger Converter — original source

The author page uses BMC69 and the original four-page PDF identifies BMC069. Both source hashes are pinned. The module has two channels, each splitting an input edge into positive rising and falling trigger outputs; IN2 is normalled to IN1. The author describes about 1 ms and +5 V output. The isolated ideal 100 kΩ / 10 nF high-pass time constant is 1 ms; a settled ideal +5 V step remains above the nominal 12/101 V threshold for approximately 3.73965 ms. That is a conditional threshold-duration calculation, not a measured trigger width. BOM lists TL074 as 8-pin DIP yet calls for a 14-pin DIP socket, preserved as a discrepancy.

Raster graph and convert requests return HTTP 422, while page-2 visual review returns HTTP 200 needs review. No native full pin topology, physical duration, comparator saturation or real circuit equivalence is claimed. See `database/source-revision-audits/bmc069-intake-1109.json`.
