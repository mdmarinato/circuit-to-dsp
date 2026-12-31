# Physical-state native precision, without promotion

[Preregistered comparison](native-physical-state-precision-preregister-2026-12-31.md)
· [Prior attribution](native-host-precision-attribution-2026-12-31.md)

Two explicit scalar diagnostic sources represent capacitor voltage and,
for RLC, the impedance-scaled inductor current. The compensated delta
source calculates increments directly; the ordered two-word source
retains a word pair for each physical state before one rounded scalar
observation. Both use the unmodified widened causal FIR host.
Reproduce with `python -m scripts.check_native_physical_state_precision
--prior previous.json` after reproducing the pinned checkpoint 108
attribution report.

All 15/15 original widened-FIR results replayed exactly. The
independent complex physical-state transfer agreed with the prior
polynomial discrete transfer for all cases (maximum normalized
reference error 1.695e-5 of the allowance). The coefficient and
target stability checks admitted the frozen comparison population.
All 30 alternative native host attempts were measured.

| Form | Qualification | Refusal | Native waveform gate |
| --- | ---: | ---: | ---: |
| Exact previous widened-FIR direct recurrence | 6 | 9 | 6/15 |
| Compensated physical delta | 13 | 2 | 13/15 |
| Ordered two-word physical state | 13 | 2 | 15/15 |

Both recover seven previously refused cases without losing any of
the six prior qualifications. All JS reference comparisons pass the
predeclared 1e-9 V/V limit; maximum candidate JS-versus-original
peak is 1.659e-10 V/V. Both forms preserve the six state/reset
controls, including a detected reset-at-every-block negative.
Within the separately sampled nominal analog target, six
observations also meet the native implementation gates for each
form: RC C 192 kHz ordinary/prewarp; RC R 48/96/192 kHz ordinary;
higher-Q RLC R 384 kHz ordinary. This is not proof of a whole-band
bound or a general rate choice.

## Two refusals retained, even with the waveform gate recovered

The higher-Q RLC inductor remains refused at 96 and 192 kHz prewarp
in both forms. The compensated delta form misses both the absolute
waveform and frequency gates. In the ordered two-word form both
impulse and dyadic waveform peaks recover below 1e-7 V/V, against
both original and candidate JS, but the frequency gate remains:
0.0410673 dB (96 kHz) and 0.0026471 dB (192 kHz) maximum gain error.
The existing limit is 0.001 dB. This relative-frequency witness
cannot be overruled by a correct waveform summary. The maximum
ordered native impulse/dyadic error to original JS across all fifteen
is 5.884e-8 / 2.452e-8 V/V respectively.

Next isolate the inductor low-frequency spectral residual, including
the nearest-binary32 scalar output's full impulse DFT (not merely
its per-sample representation floor), then independently test an
observable coordinate reconstruction that avoids cancellation.
Keep the frozen two-refusal denominator rather than substituting a
passing output. Two full reports were byte-identical (150804-byte JSON; SHA-256
`ec001453aa2b66f26ebc80944db7bc9151a880486fef6f78cbd2eb2b51fb2025`).
The eight focused tests cover state-transfer
identities/guards, the actual ordered native case, the prior-record
guard and earlier native attribution. The results remain offline
software evidence; no shipping profile, default or real DAW/hardware
claim has changed.
