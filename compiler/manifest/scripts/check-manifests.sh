#!/bin/sh
# compiler/manifest/scripts/check-manifests.sh
# Reads every package.toml of std/ and compiler/ with
# sndl.manifest, then writes each again and reads
# what it wrote, which must give the same text. The
# template and one wrong on purpose are left out.
# Run from the root of the repository with the
# sndl tool (SNDL, out/p9/sndl), which builds the
# tool of the library. MAIN names a built one.
M=${MAIN:-out/manifest}
[ -n "$MAIN" ] || "${SNDL:-out/p9/sndl}" build -o "$M" \
  compiler/manifest/tools/main.sndl > /dev/null || exit 2
files=$(git ls-files 'std/*package.toml' \
  'compiler/*package.toml' \
  | grep -v -e '^std/.template/' \
    -e '/testkind/suite_dev/')
"$M" check $files || exit 1
same=0; diff=0
tmp=$(mktemp -d)
for f in $files; do
  mkdir -p "$tmp/a" "$tmp/b"
  "$M" write "$f" > "$tmp/a/package.toml"
  "$M" write "$tmp/a/package.toml" > "$tmp/b/package.toml"
  if cmp -s "$tmp/a/package.toml" "$tmp/b/package.toml"
  then same=$((same + 1))
  else diff=$((diff + 1)); echo "DIFFERENT $f"
  fi
done
rm -rf "$tmp"
echo "rewrite: $same the same, $diff different"
[ $diff -eq 0 ]
