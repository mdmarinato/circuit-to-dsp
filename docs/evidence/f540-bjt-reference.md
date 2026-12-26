# F540 transistor capture intake: supply ambiguity

The [F540 transistor experiment](https://gwiederhecker.github.io/F540_jbook/guides/exp3a/exp3a-guide.html)
is by Gustavo Wiederhecker and Varlei Rodrigues (Unicamp). The published ZIP
link points to a ref that did not resolve. The two original CSV blobs remain
available separately at publisher commit
[`807bf4f`](https://github.com/gwiederhecker/F540_jbook/tree/807bf4fea739b19c90d573e3e3351e986988d64a/guides/exp3a/dados).
Run `python -m scripts.check_f540_bjt_reference DATA_DIRECTORY` against those
two files. The checks pin both SHA-256 digests. The raw files and images are
not redistributed here; a capture-reuse license was not established.

The collector file contains 35 nominal decade-resistor settings from 100 Ω to
3.5 kΩ and four collector-voltage columns, or 140 observations. The guide
describes a 15 V supply and mentions 10/15/18 kΩ base resistors; the file name
suggests 15.5 V, and its headings identify 10/12/15/20 kΩ. Neither text is treated
as proof of the actual rail. Under these separate assumptions, inferred
current `(Vrail - Vce) / Rc` differs by as much as **5 mA**, at 100 Ω.

For a sensitivity check, use Vce ≥ 2 V and alternate fit and held-out rows
within each base-resistor label. Fit only a straight line of inferred current
against Vce, using its extrapolated intercept divided by slope as an apparent
Early voltage. The result spans **83.2–199.8 V** under the 15 V assumption and
**15.8–19.0 V** under the 15.5 V assumption. Peak held-out residual ranges are
0.076–0.190 mA and 0.865–1.194 mA respectively. These are different conversions
of the same raw observations, not independent measurements. A smaller
residual is not evidence for the actual supply, or a device parameter fit.

The separate ramp has 2,500 rows at 0.4 ms spacing, only time and three voltage
channels. Its collector voltage reaches 15.2 V; that is not evidence for the
rail of the other capture. On 133 rows the reported base drive is below
reported Vbe. The harness keeps every row and infers neither gain nor a
cause for those readings. Capture-specific rail and resistor calibration,
base-current evidence, and device identity remain needed. These observations
do not qualify a transistor model, audio circuit, or product conversion.
