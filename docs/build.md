# Building TeeBI-SQL

Build v0.6.0 against [TeeBI dc9a8f6](https://github.com/Steema/TeeBI/commit/dc9a8f6). The v0.5.0 release used `3ef70b0`. See [the roadmap](roadmap.md) for future work.

## Linux x86-64 with Free Pascal (experimental)

On Debian 13 with Free Pascal 3.2.2, run from the TeeBI-SQL checkout:

```sh
sudo apt install fp-compiler fp-units-base fp-units-fcl fp-units-db fp-units-net fp-units-misc gcc libc6-dev binutils python3
sh build/BuildFPC.sh ../BI
python3 tests/check.py build/linux64-fpc/libTeeBISQL.so --fpc
```

The shared library exposes the same C API and needs no Lazarus, LCL or
graphical environment. The headless build supports CSV, TSV, text, JSON,
XML, Markdown and BIData. It excludes HTML, GeoJSON and XLSX. Use the
default test mode without `--fpc` for Delphi builds.

## Delphi

Use RAD Studio 13.2 command-line compilers on Windows. The default layout
has BI and TeeBI-SQL as sibling checkouts. The build reads the engine sources
directly from the TeeBI checkout. Version 0.2.0 uses [TeeBI 43e158a](https://github.com/Steema/TeeBI/commit/43e158a865df690cd641b62fd142471d7a22bedd).

```powershell
.\build\Build.ps1 -TeeBI C:\GitHub\BI
.\build\CrossBuild.ps1 -TeeBI C:\GitHub\BI
python tests/check.py
```

Build.ps1 builds Win32 and Win64. CrossBuild.ps1 builds Linux x64, macOS
Intel and Apple Silicon, and Android ARMv7 and ARM64. Use -Platforms to select
targets. Defaults assume the imported Ubuntu 26.04 SDK with GCC 15, macOS
13.3 SDK, and RAD Studio's Android NDK 27.1.12297006 (API 24). Override paths
with -LinuxSDK, -MacSDK and -NDK. Outputs go to build/`<platform>`.

The optional iosdevice64 and iossimarm64 targets require -DeviceSDK and
-SimulatorSDK respectively. Both need an imported Apple SDK. Linking,
framework packaging and signing for iOS remain unverified.

## v0.6.0 binary preview

Windows x86 and x64 use Delphi. Linux x64 has Delphi and headless Free Pascal builds.
The FPC library excludes PDF, XLSX, HTML and GeoJSON. Both Android ABIs and
both macOS architectures are cross-compiled. Device tests are pending and the macOS libraries are unsigned.

## v0.5.0 binary preview

Use [TeeBI 3ef70b0](https://github.com/Steema/TeeBI/commit/3ef70b0).
Delphi Win64 and Linux x64 passed the library and file-source tests.
The Linux FPC build passed `tests/check.py --fpc` with its library path.
The headless build excludes PDF, XLSX, HTML and GeoJSON.
Delphi HTTP access on Linux needs libcurl.so. Debian 13 tests used
libcurl4-openssl-dev. Local file queries do not require libcurl.
Android and macOS binaries are cross-compiled and untested on devices for this version.
The macOS binaries are unsigned.

## v0.4.0 binary preview

Use the engine revision above for every target. Run python tests/check.py and
python tests/test_sources.py on the host. The latter uses a loopback HTTP server
and temporary CSV and ZIP fixtures. Run tests/SourceChecks.dpr and the native
QuerySources demo as described in [file sources](files.md). Windows x64
and Linux x64 passed the library checks. Delphi Win32, Win64 and FPC Win64
passed native parser checks. macOS and Android were cross-compiled only.
Use trusted SQL and trusted files. Network sources need an HTTP backend
and HTTPS support requires the platform TLS runtime.

## v0.3.0 binary preview

Windows x64 and both Linux x64 builds passed tests/check.py. Use linux-x64 for
Delphi or linux-x64-fpc for Free Pascal. Android ARM64 ran on Android 17.
Call teebi_android_init before teebi_open as shown in the [FireMonkey demo](../examples/FireMonkey/).
The Android library needs a Java VM and application context. A standalone
shell executable lacks these. Win32 passed a C# CSV smoke test.
[Homebrew installation and runtime tests](https://github.com/davidberneda/TeeBI-SQL/actions/runs/53024305046)
passed on both macOS architectures and Linux x64. macOS builds are unsigned.
Android ARMv7 was cross-compiled only. No iOS binary is included.

## v0.2.0 binary preview

Windows x64 and Linux x64 passed the Python checks. Windows x86 passed
a C# XML-to-Markdown smoke test. Linux needs glibc 2.34 or newer, libgcc_s, libm and zlib.
The Android and macOS binaries were cross-linked and checked for the eight
C exports only. They have not been tested on devices. macOS binaries have
not been signed with a Developer ID or notarized.

From an extracted archive on Windows, Linux or macOS, pass the library path
to Python, for example `python3 tests/check.py ./libTeeBISQL.so`. Keep the examples
directory at the repository root. On Android use the library under the matching
ABI directory in your app's jniLibs folder.

The wrapper and the TeeBI engine each carry their own MIT license.
