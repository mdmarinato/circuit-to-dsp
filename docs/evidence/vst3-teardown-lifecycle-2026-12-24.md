# Leveler VST3 teardown probe (Linux)

The same pinned mono leveler module SHA-256
`07f7c9e7b73b1f5a10148e1d6d506b93030f38006f174b5cf00498264fcde88c`
was rebuilt byte-identically from the owned
[fixture](../../fixtures/factory/two-reservoir-leveler.cir) with
[DPF 4238e1c](https://github.com/DISTRHO/DPF/tree/4238e1c7f0351bbe488d79f0899c540543ac7583).
See [build instructions](../plugins.md#native-two-reservoir-leveler-preview).
Run the local probe with a fresh trusted checkout of that SDK and the
inner Linux module (rather than the bundle directory):

```sh
bash scripts/check_vst3_lifecycle.sh "$DPF" \
  "$BUILD/C2tworeservoirleveler5160d68d.vst3/Contents/x86_64-linux/C2tworeservoirleveler5160d68d.so"
```

- With a properly released processor and edit controller, 32 repeat
  lifecycles finished with an empty stderr. Each exercised activation
  and a 64-frame silent processing call at 48 kHz, verified the
  output was zero, then deactivated and released both children before
  releasing the component, factory and module.
- Retaining only the audio processor until component release emitted
  exactly the processor warning at reference count 1. Retaining only
  the controller emitted exactly the controller warning at reference
  count 1. These isolated controls never use the child after releasing
  the parent. The pinned [DPF implementation](https://github.com/DISTRHO/DPF/blob/4238e1c7f0351bbe488d79f0899c540543ac7583/distrho/src/DistrhoPluginVST3.cpp#L4310-L4361)
  checks outstanding child references and defers cleanup when needed.
- A mismatched module digest was refused before any native load.
  The first trial of the harness also showed an unrelated DPF assertion
  because the probe had omitted the output parameter queue. The final
  probe supplies this host object and checks for unexpected emissions;
  no plugin code changed.
- The existing Pedalboard 0.9.26 rate-control test on this exact
  binary still passed and reproduced the pair of warnings. Its numeric
  receipt remained
  `ecc2615672f1867af67eed7dad58278ab83f98801f248d1465b41de635d68e99`.

The messages are reproducible by retaining host-side interface references
in this probe. That localizes the reported condition; it does not attribute
the reference lifetime to a specific line in Pedalboard or prove all hosts
unload cleanly. No production workaround, DAW sign-off, media export or
hardware validation is claimed.
