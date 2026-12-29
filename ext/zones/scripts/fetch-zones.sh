#!/bin/sh
# ext/zones/scripts/fetch-zones.sh <folder> [release] [cldr tag]
# Downloads the IANA time zone database from the
# repository of its maintainers and compiles it with
# its own compiler, zic, into <folder>/zones. Needs
# git, make and a C compiler. A release is a tag, as
# 2026f. The data form is `rearguard`: summer time is
# always ahead of standard time, also in Ireland.
# Downloads too what Unicode's CLDR has on the names
# of zones in Windows.
set -e
D=${1:?usage: fetch-zones.sh <folder> [release] [cldr tag]}
R=${2:-2026f}
C=${3:-release-49-1}
mkdir -p "$D"
D=$(cd "$D" && pwd)
rm -rf "$D/tz" "$D/zones"
git -c advice.detachedHead=false clone -q --depth 1 \
  -b "$R" https://github.com/eggert/tz "$D/tz"
cd "$D/tz"
make -s VERSION="$R" DATAFORM=rearguard \
  tzdata.zi zic
./zic -b slim -d "$D/zones" tzdata.zi
echo "$R" > "$D/release"
RAW=https://raw.githubusercontent.com/unicode-org/cldr
curl -sSf -o "$D/windowsZones.xml" \
  "$RAW/$C/common/supplemental/windowsZones.xml"
curl -sSf -o "$D/timezone.xml" \
  "$RAW/$C/common/bcp47/timezone.xml"
curl -sSf -o "$D/cldr-LICENSE" "$RAW/$C/LICENSE"
