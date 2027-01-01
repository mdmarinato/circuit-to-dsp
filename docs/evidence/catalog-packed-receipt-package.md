# Checked packed source evidence in portable archives

CP721 introduces bounded verification of compact summary/full-row gzip pairs,
including exact compressed and uncompressed SHA-256, linked pair, row count,
metadata equality, size limits and refusal of tampered pairs. The three
pre-existing standalone compressed Audiout records keep their original
exact hashes and do not silently change format.

CP722 records the exact committed CP721 local version 0.10.1 package test.
Two independent `scripts/package_release.sh v0.10.1 DEST` builds have
byte-identical ZIP, TAR, POC and checksum files. All 2,831 regular files
are byte-identical between ZIP and TAR; both extracted catalogs verify
55 cases, 465 linked evidence paths and offline regeneration including
the compact BMC094 summary and its full gzip data. An otherwise identical
ZIP whose gzip last byte is altered is rejected by the extracted catalog
validator through the actual archive gate. This is a local package
diagnostic; no tag, release or deployment was published.
