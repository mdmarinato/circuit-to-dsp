# Security and privacy

- Use the local Python service for private schematics. The hosted service receives uploaded files for analysis. The server processes uploads in a temporary directory. Hosting providers may log request metadata. The hardware comparison WAV stays in the browser.
- Treat exported reports as sensitive. They can include netlists, component values, source code, file names and measurement notes. Remove private data before sharing.
- Report ordinary bugs through [GitHub Issues](https://github.com/mdmarinato/circuit2dsp/issues). For security concerns, request a private contact from **mdmarinato** without posting sensitive details, credentials or exploit steps. Include the affected version and impact privately.
- Test the latest release before reporting a defect. Verify downloaded checksums and run the service unprivileged on loopback behind an authenticated proxy where required.

[Local installation](../docs/install.md) · [Contributing](CONTRIBUTING.md)
