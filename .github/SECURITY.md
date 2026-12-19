# Security and privacy

Use the [local service](../docs/install.md#run-locally) for private designs. Hosted Studio sends schematics and netlists to the server for conversion. The service uses memory and temporary files. Hosting providers may log requests. Files used for audio playback and hardware WAV comparison stay in the browser.

The standalone HTML page processes text netlists in the browser. PDF import downloads a versioned copy of PDF.js and its worker from cdnjs. The browser checks both files against pinned SHA-384 digests before running them.

Treat exports as private. Reports may include circuit values, file names, netlists, code and notes. Share a small synthetic example instead of an original design. Verify [release checksums](../docs/install.md#verify-the-download) before use.

Run the service as an unprivileged user on loopback. For shared access, apply TLS, authentication where needed and request limits at the [reverse proxy](../docs/deployment.md). Only build plugins from trusted sources.

## Report a security concern

Use **Security → Report a vulnerability** when available. If it is unavailable, [request a private contact](https://github.com/mdmarinato/circuit2dsp/issues/new) using only a short request for a secure channel. Keep technical details, files and logs out of the public issue.

Share the Circuit2DSP version, platform, impact and minimum steps privately. Remove credentials, personal paths and identifiers. For ordinary bugs, see [Contributing](CONTRIBUTING.md).
