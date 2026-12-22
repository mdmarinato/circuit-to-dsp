# Security and privacy

## Report a security concern

**[Report a vulnerability privately](https://github.com/mdmarinato/circuit-to-dsp/security/advisories/new)** through GitHub. Include the version, input format and affected Studio, CLI or plugin operation. Describe the impact and the shortest safe reproduction. Remove secrets, personal paths and identifying data.

If you cannot access the form, [request a private channel](https://github.com/mdmarinato/circuit-to-dsp/issues/new?title=Private%20contact%20request) with the title alone. Public issues must contain no vulnerability details, logs or attachments.

## Automated code scanning

The [CodeQL workflow](workflows/codeql.yml) analyzes Python and JavaScript/TypeScript with GitHub's default security queries on the public repository, using standard hosted runners. It runs on main pushes, pull requests to main, a weekly schedule and manual dispatch; it uploads SARIF to GitHub Code Scanning, not the CodeQL database.

C++ remains covered by the separate compiled plugin checks. The plugin builder copies source files to a temporary build tree, so this workflow does not claim CodeQL coverage of the original C++ files. Generated Vult, DSP fidelity, plugin host compatibility and physical circuit behavior still require their separate validation. A successful scan is not proof that the project has no vulnerabilities.

## Protect your project

Use the [local service](../docs/install.md#run-locally) for private designs. Hosted Studio sends schematics and netlists to the server for conversion. The service uses memory and temporary files. Hosting providers may log requests. Files used for audio playback and hardware WAV comparison stay in the browser.

The standalone HTML page processes text netlists in the browser. PDF import downloads a versioned copy of PDF.js and its worker from cdnjs. The browser checks both files against pinned SHA-384 digests before running them.

Use a bundled circuit when capturing screenshots for a report. Check the Inspector, paths, browser tabs and validation output for identifying data.

Treat exports as private. Reports may include circuit values, file names, netlists, code and notes. Share a small synthetic example instead of an original design. Verify [release checksums](../docs/install.md#verify-the-download) before use.

Run the service as an unprivileged user on loopback. For shared access, apply TLS, authentication where needed and request limits at the [reverse proxy](../docs/deployment.md). Only build plugins from trusted sources.

[Latest release](https://github.com/mdmarinato/circuit-to-dsp/releases/latest) · [Report an ordinary bug](https://github.com/mdmarinato/circuit-to-dsp/issues/new?template=bug_report.md) · [Contributing](CONTRIBUTING.md)
