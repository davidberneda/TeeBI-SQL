# Publishing TeeBI-SQL

This directory is for registry release instructions and automation.
The existing [package builder](../packages/build.py) produces the artifacts.
See [build prerequisites and installation examples](../packages/README.md).

| Registry | Package | Artifact |
| --- | --- | --- |
| PyPI | `teebi-sql` (import `teebi`) | Windows x64 and Linux x64 wheels |
| npm | `teebi-sql` | Node.js tarball |
| NuGet | `TeeBI.Sql` | .NET package |

## Release checklist

- Confirm the source revision, release archives, checksums and package versions.
- Build into `build/packages/` and inspect the contents of each package.
- Install each artifact in a clean environment and run the sample query.
- Verify the target registry and package owner before uploading.
- After publication, install by name from the public registry and repeat the query.
- Update the installation instructions with the verified commands.

Keep credentials and generated packages out of Git.
