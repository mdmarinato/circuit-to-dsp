# Preregistered bounded callback resource controls

The [raw ABI diagnostic matrix](native-diagnostic-plugin-abi-2026-12-31.md)
passed the fixed five-variant, 228-attempt population. Short average
callback timing does not establish that a callback avoids allocation,
preserves its caller's floating-point mode, or meets a real-time
deadline. Test these properties independently on the same owned
Linux x86-64 diagnostic modules, source, pinned DPF and synthetic
inputs. No stable product change or DAW inference.

1. Use a process-local, glibc-specific dynamic interposer to count
   exported allocator calls only while the raw host invokes the actual
   plugin process callback. Include malloc, calloc, realloc,
   reallocarray, free, aligned_alloc, posix_memalign, memalign, valloc,
   and pvalloc. Count per thread with no allocation by the counting
   code; distinguish allocation and release calls. Do not infer that
   libc-private calls, alternate allocators, direct mappings/syscalls,
   locks or all resource acquisition are covered.
2. Run real allocator and deallocator positive controls inside a guard,
   plus an inactive guard control, before measuring any module. The
   test must refuse a missing or ineffective interposer. Keep normal
   builds/hosts usable without the diagnostic interposer. Record its
   source/compiler identity and guard ABI magic.
3. Replay every fixed ABI row (all five module variants, both formats,
   all 228 attempts including lifecycle/rate cycles, reset/reactivation,
   one-frame/irregular/in-place, independent stereo and silence) with
   the guard. Also guard the CLAP explicit reset callback separately.
   Require zero observed allocator/release calls within each callback,
   and unchanged exact output/latency compared with checkpoint 118.
   Setup, module loading, activation and host output storage remain
   outside the guarded process scope. All rows and controls remain
   visible, including failures; no selecting only passing modules.
4. On x86-64 record the MXCSR **control** bits (not sticky exception
   flags) immediately before and after each guarded callback. Require
   exact caller control preservation. This does not say which
   temporary mode the plugin uses internally. Do not alter existing
   floating-point controls or claim a general denormal-mode gate.
5. Report total callbacks, per-API counts, mode changes, trace hashes,
   first differing row and blocked attempts; repeat the bounded actual
   measurement. Timing remains a separate, non-deterministic report.
   These checks are local evidence only, not an allocation proof for
   another libc/OS/SDK, a deadline guarantee or a general deployment
   recommendation.

If a real control refuses, explain it and fix only the diagnostic
harness or wrapper when evidence identifies its cause; repeat the
full original population without weakening any gate.
