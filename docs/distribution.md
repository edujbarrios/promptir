# Standalone distribution

The Rust workflow builds and tests the native application on hosted Linux,
Windows and macOS runners, with and without the optional token feature. It
runs release executable smoke tests and creates one ZIP archive plus SHA-256
checksum per actual runner target triple. The executable has no Python or
Node.js runtime dependency. It still requires a compatible operating system
and system libraries.

## CI artifacts

Open a successful [Rust workflow run](https://github.com/edujbarrios/promptir/actions/workflows/rust.yml)
and download the artifact matching your OS and architecture. CI artifacts
are temporary and may require GitHub sign-in. These are not published releases.

## Publishing a prerelease

A maintainer with repository permissions creates a version tag matching the
Cargo package version exactly:

```sh
git checkout main
git pull --ff-only
git tag -a v0.1.0-alpha.2 -m "PromptIR standalone alpha"
git push origin v0.1.0-alpha.2
```

The workflow tests all configured runner platforms before publishing a GitHub
prerelease with the ZIPs and checksums. The release step is restricted to
version-tag pushes; normal branch/PR builds do not publish anything.
No signed installer or package-manager submission is part of this workflow.

## Installation and verification

Follow the per-OS PATH and checksum instructions in [README](../README.md).
Use `promptir --version` and `promptir doctor` to confirm the installed
binary. Upgrade by replacing it with a verified binary for the same target;
uninstall by removing the executable and optionally the dedicated PATH entry.
Project files are not changed by installation or removal.
