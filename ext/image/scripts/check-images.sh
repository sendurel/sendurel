#!/bin/sh
# ext/image/scripts/check-images.sh <folder>
# Reads each picture of a folder with ext/image, and
# compares its pixels with those that ImageMagick
# finds in a PNG file, and Pillow in a JPEG, WebP, GIF
# or BMP file. The PNG file that ext/image writes is
# compared with the picture it came from. Needs
# ImageMagick, python3 and Pillow. A good folder is
# contrib/pngsuite in the source of libpng. Run from
# the root; SNDL=path is the tool (default
# out/p9/sndl).
set -e
D=$(realpath "${1:?usage: check-images.sh <folder>}")
S=$(realpath "${SNDL:-out/p9/sndl}")
R=$(pwd)
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT
mkdir -p "$T/src/app" "$T/got"
cat > "$T/package.toml" <<'P'
[package]
name    = "local/app"
version = "0.1.0"
kind    = "app"

[dependencies]
"ext/image" = "0.1"
P
cp ext/image/scripts/check_images.sndl "$T/src/app/main.sndl"
cd "$T"
SNDL_HOME=$R "$S" build > log 2>&1 || { cat log; exit 1; }
(cd "$D" && find . -maxdepth 1 \( -name '*.png' -o \
  -name '*.jpg' -o -name '*.jpeg' -o -name '*.webp' \
  -o -name '*.gif' -o -name '*.bmp' \) -printf '%f\0' | sort -z) |
  xargs -0 out/bin/app "$D" "$T/got"
python3 - "$D" "$T/got" <<'P'
import os, subprocess, sys
from PIL import Image, ImageOps
folder, got = sys.argv[1:]
bad = n = 0
for f in sorted(os.listdir(got)):
    name = os.path.join(folder, f[:-5])
    a = open(os.path.join(got, f), "rb").read()
    if not name.endswith(".png"):
        try:
            i = Image.open(name)
            i.load()
        except (OSError, ValueError):
            print("Pillow does not read", f[:-5])
            continue
        # Pillow rounds four inks, and the 16 bits of a
        # BMP file, in another way
        most = 1 if i.mode == "CMYK" \
            or name.endswith(".bmp") else 0
        if name.endswith(("jpg", "jpeg")):
            i = ImageOps.exif_transpose(i).convert("RGB")
        b = i.convert("RGBA").tobytes()
        n += 1
        if len(a) != len(b) or any(
                abs(x - y) > most
                and (a[k | 3] or b[k | 3])
                for k, (x, y) in enumerate(zip(a, b))):
            bad += 1
            print("differs:", f[:-5])
        continue
    # 16 bits, so that the nearest 8 are taken here
    # and not cut there; a gamma value is left out,
    # as ext/image leaves it
    b = subprocess.run(
        ["convert", "png:" + name, "-endian", "MSB",
         "-depth", "16", "rgba:-"],
        stdout=subprocess.PIPE, check=True).stdout
    b = [((b[i] << 8 | b[i + 1]) * 255 + 32767) // 65535
         for i in range(0, len(b), 2)]
    n += 1
    # the color of a clear pixel is anything
    if len(a) != len(b) or any(
            tuple(a[i:i + 4]) != tuple(b[i:i + 4])
            and (a[i + 3] or b[i + 3])
            for i in range(0, len(a), 4)):
        bad += 1
        print("differs:", f[:-5])
print("%d pictures compared, %d differ" % (n, bad))
sys.exit(bad > 0)
P
