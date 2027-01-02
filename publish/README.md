# Distribute TeeBI-SQL

Use one [release configuration](release.json) for all channels. Version 0.6.0
and preview 1 mean 0.6.0rc1 for Python, 0.6.0~rc1-1 for Debian and
0.6.0-preview.1 elsewhere. Set preview to 0 for a stable release.
The native input tag remains v0.6.0. Use a new version for new binaries.

## Prepare a release

1. Attach the native ZIPs to a GitHub release or draft. Review and update
   [the pinned checksums](../packages/SHA256SUMS.txt) from the trusted builds.
   Each generator verifies the archives, downloading missing ones from the tag.
2. Run the steps below from the repository root, or use the manual workflow.
   Outputs go to build/publish/ followed by the package version.
3. Review the artifacts, licensing, names and ownership. A registry lookup
   cannot guarantee that a name can be claimed. Never commit keys or tokens.

| Channel | Package | Current target |
| --- | --- | --- |
| PyPI | teebi-sql, import teebi | Python 3.9+, Windows and Linux x64 |
| npm | teebi-sql | Node 20+, Windows and Linux x64 |
| NuGet | TeeBI.Sql | .NET 8+, Windows and Linux x64 |
| Private APT | teebi-sql | Debian/Ubuntu amd64 |
| WinGet | Steema.TeeBI-SQL | Windows x64, per-user Inno Setup |
| Homebrew tap | teebi-sql | Linux x64 and experimental Intel/Arm macOS |

Linux binaries require glibc 2.34+, libgcc_s and zlib. Apple binaries need
device tests and release signing review. Android and Windows x86 remain
separate ZIP downloads. These channels install libraries and headers or
language bindings. They do not provide a command-line SQL shell.

## Manual GitHub Actions workflow

[distribution.yml](../.github/workflows/distribution.yml) runs only on manual dispatch.
Configure a protected environment named registries with a
reviewer and main-only deployments before allowing uploads.

Run TeeBI-SQL distribution with **prepare** first. For an unpublished draft,
supply its numeric release ID in `draft_id`. The workflow checks the tag and
SHA-256 of every native ZIP before packaging. Leave the field blank for
published releases. Linux builds the bindings,
checks wheel metadata, runs an npm dry run, tests all three packages, builds
and tests the Debian payload and checks the formula syntax. Windows tests the
same bindings, builds the installer and generates manifests. Download both
artifacts for review. The workflow never deploys to berneda.com or submits PRs.

An upload run rebuilds from the same commit and pinned archives. Select pypi,
npm, nuget or bindings (all three) and enter the exact package version, e.g.
0.6.0-preview.1. A blank or mismatched confirmation skips the upload job.
After partial success, retry only the missing channel. Registries can reject
reuse of a version. Verify installation from a clean environment afterwards.

- [PyPI](https://docs.pypi.org/trusted-publishers/adding-a-publisher/): configure
  a pending trusted publisher for davidberneda/TeeBI-SQL, distribution.yml,
  environment registries. No PyPI password is needed in the workflow.
- [npm](https://docs.npmjs.com/trusted-publishers/): set the trusted publisher
  for `teebi-sql` to GitHub Actions, owner `davidberneda`, repository
  `TeeBI-SQL`, workflow `distribution.yml` and environment `registries`.
  The publish job uses GitHub OIDC with npm 11.5.1 or later on Node 24.
  No npm token or interactive login is required. Preview builds use `next`.
- [NuGet](https://learn.microsoft.com/en-us/nuget/nuget-org/trusted-publishing):
  trust davidberneda/TeeBI-SQL, distribution.yml and the registries environment
  for TeeBI.Sql. Set the environment secret NUGET_USER to the NuGet profile
  name. The builder uses dotnet pack. NuGet/login exchanges the GitHub identity
  for a temporary key immediately before dotnet nuget push.

## Local build and verification

Install Python 3.12 with wheel and twine, Node 24, npm and the .NET 8 SDK.
Run on a supported x64 system. Use a clean build directory for each release.
For a single local command run `python publish/prepare.py local`. This builds
and smoke-tests the bindings, generates the formula and then runs the native
step for the host (Inno Setup on Windows or dpkg-deb on Linux). Run it once
on each OS to prepare all six channels. This command never publishes.

To test just the bindings:

```sh
python publish/prepare.py bindings
python publish/smoke.py
python -m twine check --strict build/publish/*/bindings/*.whl
npm publish build/publish/*/bindings/*.tgz --ignore-scripts --dry-run --tag next
```

The smoke test installs local packages and checks a CSV sum of 31 in each
language. npm retrieves Koffi. Once published, verify previews with
`pip install teebi-sql==0.6.0rc1`, `npm install teebi-sql@next` and
`dotnet add package TeeBI.Sql --version 0.6.0-preview.1`.
Use the unversioned commands for stable releases.

## Signed APT repository

See the [Debian and Ubuntu archive assessment](debian-ubuntu.md) for official inclusion.

[Install on Debian or Ubuntu](https://berneda.com/teebi-sql/apt/). The signing key
fingerprint is `836439503ADB68FBF980F30CCC704A5E72FECAC7` (expires 2029-12-30).
The SHA-256 of [teebi-sql.gpg](https://berneda.com/teebi-sql/apt/teebi-sql.gpg)
is `85939c3dc28b5a54e2490d9be8316c00bf128d2530bc3ac7b3c428b2839e9347`.

Build on Debian or Ubuntu with dpkg-dev and gzip. Include earlier debs in the
staging directory before indexing if keeping past versions.

```sh
python3 publish/prepare.py deb
repo=build/publish/0.6.0-preview.1/apt
dpkg-deb --info "$repo"/*.deb
bash publish/index-apt.sh "$repo"
```

Transfer the staging directory to the Windows signing account. Verify the
payload against the approved native release and the checksums in Packages
and Release. In PowerShell 7 run `./publish/Sign-Apt.ps1 -Repository <directory>`.
The private key and DPAPI-protected passphrase stay under
`%LOCALAPPDATA%/TeeBI-SQL/apt-signer`. Keep a secure offline backup with
a recovery method independent of the original Windows profile. The Initialize
switch is only for first setup. Do not generate a replacement on a new host.
For an independent Linux signing setup, sign-apt.sh combines indexing and signing.

Verify InRelease and Release.gpg with gpgv against the pinned key. Publish
only the debs, Packages, Packages.gz, Release, Release.gpg, InRelease and
teebi-sql.gpg at /teebi-sql/apt/. Keep the HTML guide in place and preserve
the live APT files when deploying site/public. Test apt update and apt
install in an isolated client. Plan key renewal before expiry and update
the published digest whenever the public key file changes.

## WinGet

The generator targets Microsoft manifest schema 1.28.0. Validate the final
manifests with a recent WinGet client. The
[Windows CI run](https://github.com/davidberneda/TeeBI-SQL/actions/runs/53023915949)
built and silently installed the v0.3.0 installer and tested its DLL.

Run `python publish/prepare.py windows` on Windows with Inno Setup 6.3+
on PATH or in its default directory. The installer places the DLL, C header
and licenses under the current user's local Programs directory. Test install,
upgrade and removal in a clean VM. If signing the installer, update the
generated InstallerSha256 with the digest of the final signed file.
Attach the exact EXE to the native GitHub release. Check its URL and digest.
Run `winget validate --manifest <version-directory>` and test a local manifest
install before submitting the generated manifests/s/Steema/TeeBI-SQL tree
by [pull request to Microsoft](https://learn.microsoft.com/en-us/windows/package-manager/package/winget-validation).
After acceptance use `winget install --id Steema.TeeBI-SQL --exact`.

## Homebrew

Run `python publish/prepare.py brew`. Review Formula/teebi-sql.rb and put
it in the Formula directory of the [public tap](https://github.com/davidberneda/homebrew-teebi).
Test with `brew tap davidberneda/teebi`, `brew install davidberneda/teebi/teebi-sql`
and `brew test davidberneda/teebi/teebi-sql` on each supported system.
The short name works after tapping if unambiguous. No homebrew-core
submission is assumed.
