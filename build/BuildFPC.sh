#!/bin/sh
set -eu

# Run from anywhere. The optional argument is the TeeBI checkout.
cd "$(dirname "$0")/.."
sources="${1:-../BI}/sources"
out=build/linux64-fpc
if [ ! -f "$sources/BI.SQL.Script.pas" ]; then
    echo "Missing TeeBI sources in $sources" >&2
    exit 1
fi
mkdir -p "$out/units"
fpc -B -Mdelphi -Cg -O3 -Xs -g- -Sa- -Cr- -Co- -dRELEASE \
    -dTEEBI_HEADLESS -dTEEBI_VERIFY_RELEASE \
    -Fu"$sources" -FU"$out/units" -FE"$out" -olibTeeBISQL.so TeeBISQL.dpr
