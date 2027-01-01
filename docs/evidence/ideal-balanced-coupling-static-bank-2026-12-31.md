# Static matched ideal differential bank (CP680)

The four hypothetical 600, 2,000, 10,000 and 100,000 ohm differential loads
compile the exact generic FOH sources in CP677. The builder refuses any mutated
CP677 or CP679 receipt and checks source identity, qualification scope and
complete route export before writing static JS. CP679 independently exercised
the multitone holdout only for 2,000 and 100,000 ohm; the bank exposes that
distinction. Actual Node factory tests confirm independent initialization,
finite antiphase results and deterministic reproduction. This does not
qualify the complete BMC047, real fitted capacitance, TL074, phantom power,
hardware, plugin, or physical fidelity. This is not yet a UI or live input.

CP681 adds a numerical runtime, requiring an explicit fixed hypothetical load,
exactly 48 kHz, a dense finite input array bounded to ±0.1 V, and a zero first
sample. The entire partition and signal are validated before creating the
compiled state; no resampling or assumed default load. Four load cases were
checked against an independent continuous piecewise-linear capacitor update
for 2,048 frames each, with exact repeated and partitioned output. Accessor,
sparse, out-of-range, nonnumeric and incomplete inputs fail before state
construction. This is a bounded generic calculation, not a circuit or driver
qualification.

CP682 adds a strict one-column `in1` ASCII CSV adapter and original 19,200-frame
engineering example (31, 1,103 and 17,011 Hz; tapered probe followed by zero
input). Every fixed load returns separate signed `positive_V,negative_V`
columns, with equal peak and RMS magnitudes. The CSV rejects unspecified
load/rate and nonzero initial input, and never labels a settling output tail as
zero. Shared CSV parser now explicitly supports one channel while preserving
2/4/6-channel tests and pinned HTTP assets at both paths. No audio file,
hardware source, streaming, or input-device permission is used.

CP683 adds a standalone local numerical page with explicit load choice, no
default, local example, confirmed-rate user CSV and separate signed CSV
download. Changing any selection invalidates earlier results and pending
reads. All five new assets and the shared CSV utility are exact SHA-256-pinned
and tested at both HTTP mounts, including six tamper refusals. No live audio
or microphone permission is used by this limited reference. Browser UI
qualification is still pending; no catalog promotion yet.

CP684 exercises the actual UI script with a simulated DOM: missing load,
pending file invalidated by selection change, invalid zero-start refusal,
successful recovery, and confirmation revocation. The real Chromium runner
is mandatory in both static and Studio checks at root, prefixed and offline
file mounts, 390/1000 px, with download bytes, refusal/recovery, and no capture
or outbound HTTP. Local Chromium binary is missing, so actual browser
execution remains pending on CI; the Node suite and syntax checks pass.

CP685 links the generic numerical reference from BMC047's observed_review
card, retaining all earlier source/physical blockers and actual 24 translated
model refusals. The holdout and static-bank evidence are linked; the case
does not move to known_profile or acquire playback. Package inventory now
requires all new page assets, builder and diagnostics while preserving
historical member sets. Twelve catalog and eight BMC047 tests plus the Node
catalog filter pass. Browser CI remains mandatory at integration.

CP686 supplies a deterministic original-source-only ZIP, SHA-256
a4251f9b59acaeda7073b5971a323ff648dabf356fa5f965c36b3be9e96ba963. Four named
load directories contain exact Vult source, two original numerical
receipts and manifest with byte counts and hashes. All four extracted
sources compiled using Vult; receipt mutation refuses. The exact archive
has a pinned download at both HTTP mounts, tamper refusal and required
package membership. No manufacturer drawing or executable is distributed.

CP687 adds local native CSV processing with the exact source-only bank,
explicit fixed load/rate, whole-input validation before compilation and
atomic no-replace output. Actual native C++ and static JS process the same
19,200-frame engineering example for the four fixed loads, 153,600 compared
scalar outputs per host, exact signed antiphase and worst JS/native
difference 40.28 nV (2 kΩ). Invalid samples, rate, load and existing output
are refused before compilation. This is digital numerical parity only,
not a hardware, DAW or device qualification.

CP688 verifies two independently generated local v0.10.1 archive sets of
the exact CP687 Git commit/tree. All 2,744 regular ZIP/TAR files match
SHA-256 byte-for-byte across formats, 33 required members, 437 registry
evidence paths, and 52 cases regenerate offline. Thirteen targeted Python
tests on the extracted TAR pass, including actual native/static CSV parity,
and the source-only ZIP regenerates exactly. No GitHub release, tag or
deployment was published. Browser execution is still pending macro CI.
