#!/bin/sh
# std/archive/scripts/make-data.sh
# Makes the archives under data/ that the tests
# read: each by a usual tool, so that the tests
# show that this package reads what others write.
# Needs zip (Info-ZIP), GNU tar, gzip, zstd and
# python3, 3.14 or later: PY names another one.
# Run from std/archive. The files are committed;
# run it again only to change them.
set -e
D=$(pwd)/data
W=$(mktemp -d)
trap 'rm -rf "$W"' EXIT
export TZ=UTC
mkdir -p "$W/t/dir"
printf 'hello, archive\n' > "$W/t/hello.txt"
i=0; while [ $i -lt 40 ]; do
  echo "line $i of a text that packs well"
  i=$((i + 1))
done > "$W/t/dir/lines.txt"
printf '#!/bin/sh\necho hi\n' > "$W/t/run.sh"
chmod 755 "$W/t/run.sh"
printf 'ab' > "$W/t/dir/tiny"
long=a-folder-with-quite-a-long-name
mkdir -p "$W/t/$long/$long/$long/$long"
printf 'deep\n' > \
  "$W/t/$long/$long/$long/$long/a-file-with-a-long-name.txt"
ln -s hello.txt "$W/t/link"
find "$W/t" -exec touch -h -d '2024-01-02 03:04:06' {} +
cd "$W/t"
rm -f "$D"/*
# Info-ZIP: a packed entry, stored ones, folders,
# a mode and a link
zip -q -r -y -X "$D/infozip.zip" .
# GNU tar: its own header for a long name
tar --format=gnu -b 1 --owner=0 --group=0 \
  -cf "$D/gnu.tar" .
# pax: an extended header for a long name
tar --format=pax -b 1 --owner=0 --group=0 \
  --pax-option=delete=atime,delete=ctime \
  -cf "$D/pax.tar" .
# tar and gzip together
tar --format=gnu -b 1 --owner=0 --group=0 \
  -cf - hello.txt dir | gzip -n -9 > "$D/tree.tar.gz"
# tar and zstd together, and a zip archive whose
# entries are packed with Zstandard, a link too
tar --format=gnu -b 1 --owner=0 --group=0 \
  -cf - hello.txt dir | zstd -q -19 --check \
  > "$D/tree.tar.zst"
"${PY:-python3}" - "$D" <<'EOF'
import sys, zipfile
z = zipfile.ZipFile(sys.argv[1] + '/zstd.zip', 'w',
                    zipfile.ZIP_ZSTANDARD)
z.writestr('note.txt', 'from python\n' * 20)
z.writestr('sub/empty', '')
link = zipfile.ZipInfo('link')
link.create_system = 3
link.external_attr = 0o120777 << 16
link.compress_type = zipfile.ZIP_ZSTANDARD
z.writestr(link, 'note.txt')
z.close()
EOF
# Python's zipfile, and names that leave the
# folder
python3 - "$D" <<'PY'
import sys, zipfile, tarfile, io
d = sys.argv[1]
z = zipfile.ZipFile(d + '/python.zip', 'w',
                    zipfile.ZIP_DEFLATED)
z.writestr('note.txt', 'from python\n' * 20)
z.writestr('sub/empty', '')
z.close()
z = zipfile.ZipFile(d + '/slip.zip', 'w')
z.writestr('fine.txt', 'fine')
z.writestr('../evil.txt', 'evil')
z.close()
t = tarfile.open(d + '/slip.tar', 'w',
                 format=tarfile.USTAR_FORMAT)
for name in ('fine.txt', '../evil.txt'):
    i = tarfile.TarInfo(name)
    i.size = 4
    t.addfile(i, io.BytesIO(b'evil'))
t.close()
PY
ls -l "$D"
