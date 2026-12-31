#!/usr/bin/env bash
# Build a flat APT repository in a staging directory. Never upload keys.
set -euo pipefail
cd "${1:?directory containing the deb files}"
key=${2:?signing key fingerprint}
[[ "$key" =~ ^[[:xdigit:]]{40,64}$ ]]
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
gpg --batch --yes --export "$key" > teebi-sql.gpg
test -s teebi-sql.gpg
gpg --batch --yes -u "$key" --clearsign -o InRelease Release
gpg --batch --yes -u "$key" -abs -o Release.gpg Release
gpgv --keyring "$PWD/teebi-sql.gpg" InRelease
gpgv --keyring "$PWD/teebi-sql.gpg" Release.gpg Release
