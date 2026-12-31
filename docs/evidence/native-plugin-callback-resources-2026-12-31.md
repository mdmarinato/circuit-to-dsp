# Local diagnostic plugin callback resources

The [preregistered callback resource controls](native-plugin-callback-resources-preregister-2026-12-31.md)
replay the exact [checkpoint 118 raw ABI evidence](native-diagnostic-plugin-abi-2026-12-31.md).
All five freshly rebuilt plugin receipts, including both native
binaries and all generated source hashes, were byte-identical to
their frozen owned receipts. The process-local interposer is
limited to Linux x86-64 glibc.

## Guard validation and full population

The guard counts exported malloc, calloc, realloc, reallocarray,
free, aligned_alloc, posix_memalign, memalign, valloc and pvalloc
entry calls only on the currently guarded callback thread. It
records the x86 MXCSR control bits (DAZ, rounding, exception
masks and FTZ; not sticky status flags) before and after the
callback. The host resolves the guard outside the callbacks.
The guarded invocation is deliberately not a general sandbox or
an instrument for other applications.

The missing-guard control refused. The inactive guard counted
zero. Each positive allocation API was observed, including
seven free calls and two realloc entries (the explicit realloc
and the nested public realloc reached through reallocarray).
The controlled MXCSR change was detected (8064 to 16256) without
any observed allocator call. These controls establish that the
detector was active and not reporting constant zeros.

| Frozen population, one run | Rows | Process callbacks | Explicit CLAP reset callbacks | Exported allocator calls | Caller MXCSR control changes |
| --- | ---: | ---: | ---: | ---: | ---: |
| All five variants, two ABIs | 228/228 | 468,816 | 5 | 0 | 0 |

Every raw trace hash and latency assertion matches the frozen
ABI receipt, including all 48 kHz processing, all three bypass
rates, same-instance cycles, irregular/one-frame/in-place
partitions, independent stereo and resets. No missing guard or
unmeasured row was counted as a pass. The entire measurement was
repeated on the same freshly rebuilt bundles: the two resource
reports are byte-identical, SHA256
`e9ecdeddede0264bbcf6381d8a719d1fe25b24751f2b731ed8a8916eff1e0e72`.
The separate instrumented timing receipt SHA256 is
`85d7e6fe1c3e96565b9f3d5f55493135f440b081d1e540d5b1161f4bb25e184f`.

Reproduce with:

```sh
python -m scripts.check_native_callback_resources \
  --dpf /path/to/pinned/DPF --out /new/output-directory \
  --prior /path/to/exact-checkpoint-118-qualification.json --repeat
```

Fourteen focused tests passed, including actual allocator controls,
the missing guard control, malformed/omitted callback counts and
a positive parsed violation. The normal raw ABI host still works
without the optional interposer; the resource-specific invocation
requires it.

This reports zero observed calls to the enumerated exported
allocator entries, not a universal allocation-freedom claim.
Libc-private calls, alternate/custom allocators, direct mappings
and syscalls, locks, thread creation, and other resources are
not covered. The observation does not establish a general
denormal handling result, instantaneous internal MXCSR state,
worst-case execution time, DAW behavior or adaptive rate product
qualification. No supported product profile, release, or deployment
changed.
