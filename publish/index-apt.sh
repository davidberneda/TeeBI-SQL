#!/usr/bin/env bash
set -euo pipefail
cd "${1:?directory containing the deb files}"
test -n "$(find . -maxdepth 1 -name '*.deb' -print -quit)"
dpkg-scanpackages --multiversion . /dev/null > Packages
gzip -n -9 -c Packages > Packages.gz
{
  echo 'Origin: TeeBI-SQL'
  echo 'Label: TeeBI-SQL'
  echo 'Architectures: amd64'
  echo "Date: $(LC_ALL=C date -Ru)"
  echo 'SHA256:'
  for f in Packages Packages.gz; do
    printf ' %s %s %s\n' "$(sha256sum "$f" | cut -d' ' -f1)" "$(stat -c%s "$f")" "$f"
  done
} > Release
