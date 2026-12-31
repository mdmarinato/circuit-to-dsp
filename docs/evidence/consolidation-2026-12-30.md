# Circuit2DSP consolidation and next qualification gates

[Roadmap](../roadmap.md) · [Verification commands](../testing.md) ·
[Import limits](../import.md) · [Preview boundary](../preview-status.md)

Consolidation baseline: main `492ff027741891aa1c2c967a2754c5c285f768ad`.
The functional checkpoint 97 head is
`75b2c2309fd5ec915eb3fe9e0d94195d9ea2019f` (tree
`2bf0ce2a02080eb30dc21e7939749d6fc4a4e24a`).
It contains 97 successive commits, 267 changed files and 20,786
insertions / 176 deletions relative to that main. This index and
the changelog are a subsequent documentation checkpoint. No released
binary, deployment, hardware comparison or default migration is implied
by consolidating source.

## Branch reconciliation

At the integration review, main was an ancestor of the checkpoint
branch and there were no other open pull requests. Existing workflow,
native-label, NPN, op-amp, Studio, performance and scan-regression
branches had their patches represented in main or the candidate
(`git cherry -v`). The older release and validation tips were ancestors
or had no new patch. The one unmatched historical patch was
`9347a2b44c50f455c2ee62189bc7575882d5c529`, an explicitly temporary
preview validation workflow, not a missing product capability. Keep
these refs for history; do not merge obsolete branches or delete tags
to make the graph look tidy.

## Macro evidence matrix

| Layer | Established software evidence | What must remain withheld |
| --- | --- | --- |
| Graph recognition and intake | [KiCad audit](../kicad-audit.md), original graph identities and pin/net/override checks; [Markdown records](markdown-spice-record-boundary-2026-12-30.md), [standalone guards](standalone-spice-markdown-2026-12-30.md) and earlier SPICE state/options tests. | Unknown pins, values, dependencies, temperature, topology or initial states must not be guessed or discarded. Image recognition is review-first. |
| Ordinary conversion and export | Existing supported profiles and explicit qualifications remain unchanged. New MNA audits, alternate RLC kernel and Sallen-Key precision profiles are **opt-in** and fail closed before publishing. [CLI population](mna-cli-boundary-corpus-2026-12-30.md), [source receipts](mna-bundle-verifier-2026-12-30.md). | No arbitrary analog circuit, silent candidate substitution or claim that a diagnostic overrules an export refusal. |
| Numerical fidelity | [Cross-checkpoint replay](validation-corpus-replay-comparator-2026-12-30.md) matched 79 inputs and 25 published sources between exact checkpoints 70 and 72 (51 MNA selections: 12/39 published/refused, 28 two-word selections: 13/15). Independent ngspice, full MNA and physical-unit probes, native and JS precision, conservation and waveform identities are distinct evidence. | The population and its original gates remain fixed. The result is not a claim that every circuit or every target precision qualifies. |
| Temporal/precision research | [Passive extended tails](mna-ordered-rc-tail-2026-12-30.md), [modal holdouts](mna-passive-tail-holdout-2026-12-30.md), [guarded weak RLC](mna-guarded-rlc-reference-2026-12-30.md), [active temporal](mna-active-time-conservation-2026-12-30.md), [two-word Sallen](sallen-two-word-cli-2026-12-30.md). | A long independent reference or split observation does not itself qualify a scalar kernel, default export, hardware or shorter capture. |
| Studio and platform | Production Node control-flow tests, actual HTTP graph refusal/recovery and bounded source generation. The authored browser checks are now part of the real Studio CI runner, including standalone and both mounts. | Local Chromium binary unavailable; final candidate browser, touch, physical audio interfaces and specific DAW behavior need separate results. |
| Release readiness | Current package identity is 0.10.1. Source integration can proceed through the existing required checks and repository merge policy. | No new package or release necessary merely to merge source. Only consider a versioned candidate after full CI, reproducible archives and verification of the documented download boundaries. Do not replace stable on incomplete evidence. |

The exact checkpoint 84 isolated suite ran 1,115 tests: 1,113 passed,
two skipped, zero failures. Exact checkpoint 95 ran all 48 SPICE test
modules' cases and all 20 Node control-flow tests successfully.
Checkpoint 96 added an 84-baseline-failure regression (five new tests,
36 focused cases passed); checkpoint 97 passed 22 Node checks on the
actual remote tree and checked both HTTP mounts. These counts belong
to their stated revisions, not to the final integration candidate.
The complete candidate still requires the project's ordinary
`make verify` and plugin CI. Do not merge while these checks are
pending or failing. The integration PR and its exact commit/check
results are the authoritative final record.

## Next work, in order

1. **One end-to-end reference product, not a larger catalog.** Choose
   a permissively usable or newly authored fixed RC/RLC filter and a
   documented active filter. Start with the native drawing, validate
   pin mapping and actual component values, run the standard and
   explicitly gated candidate paths, verify the downloaded source,
   compile native output, and exercise one real DAW at declared
   channels/sample rates. Use a calibrated interface and measured input/
   output WAV only when hardware is available. Keep software and
   hardware verdicts separate. This yields a usable proof of the
   product's drawing-to-DSP promise rather than another isolated demo.
2. **Generalize recognition conservatively.** Freeze a stratified held-out
   collection of native KiCad, flat SPICE, Markdown and reviewed raster
   uploads; include unseen drafting conventions, mismatched declarations,
   incomplete data and intentionally broken controls. Measure topology,
   values, correct refusals and manual-review yield independently. Only
   expand a supported input class after reproducible held-out coverage.
3. **Improve numerical decisions per topology.** Add prospectively
   seeded component-tolerance runs for the validated RLC and active
   paths; compare across sample rates, stimulus families and target
   precision. Track the worst qualifying and nonqualifying strata,
   including slow decay and near repeated poles. Keep existing bounds
   until a separate candidate passes every published observation;
   require complete artifact receipts before considering wider admission.
4. **Product reliability and portability.** Test browser/standalone
   workflow, keyboard and physical mobile device handling, export/app
   parity, latency/CPU and real plugin host state recall. Consolidate
   the CI evidence matrix by feature and test only the changed scope
   in fast development checks, with complete CI at integration.
5. **Release only against a verified deliverable.** Freeze an exact
   main commit, build reproducible ZIP/TAR and standalone player,
   verify SHA-256 and licensing/notes, then decide whether a candidate
   is warranted. Keep stable release, tags and live service untouched
   until the release and deployment gates are separately satisfied.

A missing physical reference, unqualified device or failed check is
a finding to expose and prioritize, not a reason to loosen a gate.
