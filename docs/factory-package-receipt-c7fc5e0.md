# Local package provenance receipt: c7fc5e0

Checked at **2026-12-24 03:46 UTC** in a clean, detached checkout of
commit **c7fc5e024a71dac04e319357ff651eda54d48d35** and tree
**0466518f1e0eb29e27bf902bd1cfc60178bdf0b6**.

The [default source packager](../scripts/package_release.sh) emitted the
four files below. [Archive verification](../scripts/check_release_archive.py)
confirmed all **642 regular paths per archive**, including file bytes and
executable bits, verified POC 00 against the committed HTML, and checked
the full checksum manifest. Replay with the **--reproduce** flag matched
the bytes of both containers.

| Local audit output | SHA-256 |
| --- | --- |
| circuit2dsp-0.10.0-rc.2.tar.gz | 4bdfb3cea054cec937bb9bd5224ab3127fbbf8f7e77aba5fef817ac0f073612d |
| circuit2dsp-0.10.0-rc.2.zip | 95e460453ab3569d2903fdeac97bbe59ac82e823b88d789f02c340fb7ecebbfa |
| poc-00.html | a5af4fb6ee69978a5d346f5aaecde8f17bdd995e02eb5bd569f14ba05446054a |
| SHA256SUMS.txt | 747b14038cf8a5dccabb55cb58c20f6cf023db28592a8d2018b129a9e6c804d3 |

The archive verification report SHA-256 was
**5cfa070fb2b7a692beee95f95e75221862773f47e1c8df614e1a4cdfb7803d5b**.

The [opt-in POC 01 packager](../scripts/package_poc01_local.py) separately
emitted the neutral **poc-01-local-preview.html** (SHA-256
**1851a3b5cf4ec0352e00b08c8d095054f2859263db8ed2e171b05c2736a2fac8**)
and **provenance.json** (SHA-256
**6c4fda6c365f77c4db8526fd2cfd254b20854005e39f1a240146a82b22263574**).
All five POC inputs matched the bytes of their corresponding members in
the default source ZIP. The assembled standalone HTML was absent from
the default output directory and source archive members.

The RC2 names above reflect committed preview metadata only. This is not
the published RC2, a new candidate, a release, or a DAW or hardware result.
No tag, artifact delivery or deployment took place. See the
[package procedure and distribution boundaries](factory-package-provenance.md).
