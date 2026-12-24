# Alternating-clock transport: exact ordinal lab

This authored test models transport of integer tokens, not electrical
voltage or waveform reconstruction. It is not the Dune self-sensing switch,
a BBD implementation shipped by Circuit2DSP, or evidence from hardware.

Hypothesis: with an even stage count `L` and an initially empty pipeline,
a token latched at even-numbered strobe `n` must emerge at strobe
`n+L-1`. Partition host blocks as (start, end], so a strobe on an exact
boundary belongs once to the preceding block. A halt stops the bucket
transfers and preserves fractional phase; it does not purge stored tokens.

The exact authored schedule uses 1/2, 2/3, 0, and 4/3 transfers per host
frame over [0,8], (8,13], (13,23], and (23,65], respectively. A causal
stage-by-stage implementation is compared with a separate exact oracle
that algebraically inverts cumulative phase for ordinal edge times,
without maintaining stage state. The first resumed strobe is at frame
23.5, not frame 23 or 23.75. No strobe occurs during the halt; the
boundary strobe at frame 8 is seen once.

At 8, 16 and 32 stages the result is 63 strobes and 32 loaded tokens;
respectively 28, 24 and 16 emerge. The remaining 4, 8 and 16 are still
resident. Whole-window, irregular, and per-frame calls matched exactly.
A deliberately restarted empty pipeline loses stored tokens, and using
only the current period to infer the latency misses the first token's
actual event time. These are numerical falsifiers of the proposed
transport semantics, not validation of an oscillator, antialiasing,
voltage fidelity, or real-time performance.

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests:. python -m unittest test_alternating_clock_transport -v
```
