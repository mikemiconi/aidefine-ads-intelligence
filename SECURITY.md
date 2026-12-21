# Safety and private reports

The reviewed release is a local, read-only analysis and teaching tool. Its ZIPs are intended for isolated projects. Compare the SHA-256 digest of the downloaded archive with the release checksum and inspect SKILL.md and bundled scripts before installation.

Do not share exports, access tokens, logs containing identifiers, audience records or client campaign data in issues. Reproduce problems using the included synthetic cases when possible. For sensitive issues use a private report to the repository owner via GitHub private vulnerability reporting when enabled. Do not publish sensitive details while arranging contact.

Use a separate directory and pseudonymous tenant per client. Keep all real data outside the repository. The CLI has no network transport. Inspect reports before sharing and do not trust uploaded configurations. A connected host must authenticate every request, enforce authorization and implement isolation separately. No scheduled tasks, automatic sending or account changes are enabled. The static demo receives no file uploads.

The manifest and checksum files detect unintended edits. They are not digital signatures. Verify the origin of the release separately.
