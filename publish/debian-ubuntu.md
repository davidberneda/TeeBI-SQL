# Debian and Ubuntu archive assessment

The [direct amd64 download](https://berneda.com/teebi-sql/apt/teebi-sql_0.2.0~rc1-1_amd64.deb)
works without adding a repository. We tested the local-file install in
clean Debian 12 and Ubuntu 24.04 containers. The C example returned 31 on
both. The optional [APT source](https://berneda.com/teebi-sql/apt/#updates)
is maintained by the project. Neither installation method implies inclusion
in a distribution archive.

## Findings for 0.2.0~rc1-1

- [prepare.py](prepare.py) repackages the prebuilt Linux library and C header.
  The [release build](../docs/build.md) needs RAD Studio and a separate TeeBI
  checkout. [Debian Policy §2.2](https://www.debian.org/doc/debian-policy/ch-archive.html#the-main-archive-area)
  requires main packages to build and run with dependencies in main.
  MIT licensing alone does not resolve the compiler dependency. Policy
  describes contrib for free software needing external tools. That route
  needs sponsor review and would still require maintainable source packaging.
- We tested Free Pascal 3.2.2 on Debian stable using the library source
  and [TeeBI 43e158a](https://github.com/Steema/TeeBI/tree/43e158a).
  With the engine units in ./sources, run
  `fpc -Mdelphi -Cg -Fusources -FU/tmp -FE/tmp TeeBISQL.dpr`.
  The first failure was System.SysUtils. Substituting SysUtils in a temporary
  copy exposed the Graphics dependency in BI.FPC. Investigate Lazarus LCL
  units or isolate the nonvisual code. Further compiler issues may remain.
  BI.SQL.Script conditionally excludes GeoJSON and XLSX readers under FPC.
  Test format parity before advertising the same features.
- The amd64 library depends on libgcc_s, libc, libm and zlib.
  `readelf -d` showed no SONAME. Lintian reported a missing SONAME, a
  missing Debian changelog and group-writable file and directory modes.
  For the archive, [follow the shared library policy](https://www.debian.org/doc/debian-policy/ch-sharedlibs.html).
  Choose an ABI version, e.g. libTeeBISQL.so.0, and separate the runtime
  (libteebisql0) from headers and linker symlink (libteebisql-dev).
  These are proposed names. A teebi-sql metapackage would need justification.

## Recommended sequence

1. Establish a clean headless Linux build using only Debian main tools.
   Pin both source revisions. Package TeeBI separately or agree with a
   sponsor on a combined source release. Audit all bundled code, notices
   and redistribution terms. No downloads during the package build.
2. Check [work in progress](https://www.debian.org/devel/wnpp/being_packaged),
   [requests](https://www.debian.org/devel/wnpp/requested) and
   [NEW](https://ftp-master.debian.org/new.html). No TeeBI or TeeBI-SQL
   match appeared in these lists at review time. Identify a maintainer
   for future fixes. File a [WNPP](https://www.debian.org/devel/wnpp/)
   Intent To Package if taking responsibility, or a Request For Package
   if seeking a maintainer.
3. Create a Debian source package with debhelper, debian/control, rules,
   changelog, copyright, source/format, installation lists and shared
   library metadata. Normalize modes to 0755 for directories and 0644 for
   ordinary data files. Run sbuild on unstable, Lintian and autopkgtest.
   Include a C link test, the CSV sum and the cross-format JOIN.
4. Seek [sponsorship via Debian Mentors](https://mentors.debian.net/intro-maintainers/)
   and file an RFS if needed. A sponsor reviews and uploads the package.
   A new source package goes through NEW review. Acceptance into unstable
   does not put it into an existing stable release.
5. [Ubuntu recommends Debian first](https://ubuntu.com/project/docs/how-ubuntu-is-made/processes/new-packages/).
   New Debian unstable packages normally sync into the Ubuntu development
   series before Debian Import Freeze. After that, request a sync and any
   applicable freeze exception. Track the actual component and migration.
   For a justified Ubuntu-only package, seek Ubuntu sponsorship directly.
   A Launchpad PPA still requires users to add a source.

No ITP, RFP, sponsorship request or archive upload has been made.
