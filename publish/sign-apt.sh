#!/usr/bin/env bash
# Build a flat APT repository in a staging directory. Never upload keys.
set -euo pipefail
bash "$(dirname "$0")/index-apt.sh" "$1"
cd "${1:?directory containing the deb files}"
key=${2:?signing key fingerprint}
[[ "$key" =~ ^[[:xdigit:]]{40,64}$ ]]
gpg --batch --yes --export "$key" > teebi-sql.gpg
test -s teebi-sql.gpg
gpg --batch --yes -u "$key" --clearsign -o InRelease Release
gpg --batch --yes -u "$key" -abs -o Release.gpg Release
gpgv --keyring "$PWD/teebi-sql.gpg" InRelease
gpgv --keyring "$PWD/teebi-sql.gpg" Release.gpg Release
