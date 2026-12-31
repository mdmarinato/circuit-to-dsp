# Preregistered holdout pole-feasibility and bounded tail diagnostic

The [out-of-sample holdout](native-adaptive-holdout-2026-12-31.md)
retains two physical-margin blocked decks (RC slow tail and
low-resonance narrow RLC), three measured tail/frequency refusals
in the low-resonance moderate RLC, and two distinct high-resonance
inductor frequency refusals. The last two belong to a separate
roundoff attribution, not a tail correction.

First audit the exact checkpoint 133 plan across all 280 candidate
observations. For each network and rate/mapping pair, evaluate the
existing physical-state coefficient, pole and target-rounding
guard on every output without modifying its limits. The nominal
selector previously chose a pair before this separate guard;
report the intersection of all-output nominal eligibility and
all-output original physical guards. Retain all original selected
pairs and refusals. No selecting a different actual pair or
compiling a guard-blocked case. Explicitly report whether any
common pair exists for both originally blocked decks; distinguish
the internal pole margin from finite capture.

Separately freeze the low-resonance moderate and low-resonance
broad RLC decks (all three oriented outputs each), at their actual
384 kHz ordinary pair. The former misses the unchanged finite
8192-base-frame tail/implementation gate and the latter is a
matched low-resonance control. Extend only the identical base
impulse with exact zero samples to 32768 base frames, preserving
the first 8192 samples and the causal FIR path, state, rate,
source and compiler. Require original JS/candidate/native and
independent stable-reference trace hashes for the entire old
prefix to match (if the previous binary64 polyphase operation
changes with length, report nonidentity rather than silently
aligning or adjusting). Compare raw extended actual compiled
original JS, candidate JS, stable JS and native against the
existing discrete theory, terminal 256-sample 1e-12 V/V limit,
original relative implementation gates (0.001 dB/0.01 degree)
and the same 1e-9/1e-7 absolute reference allowances; retain
separate old J and stable S comparisons. Recompute raw oriented
voltage sums against binary64 wire, and omit output negative.
Report original and extended qualification side by side and
no product admission from a longer observation. Keep every
selected observation and tool failure. Repeat the report.
