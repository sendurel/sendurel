# ext/qr/scripts/check_qr.py <driver> [count] [seed]
# Checks the symbols of ext/qr against programs
# of other people. <driver> is tools/main.sndl,
# built. Needs the Python packages qrcodegen (of
# Project Nayuki), segno, zxing-cpp, pyzbar,
# opencv-python-headless and numpy, and the zbar
# library.
#   1  each version and level, with each mask and
#      each of three modes: the modules are those
#      that qrcodegen makes. segno is used to find
#      how much a version holds. Its own modules
#      differ where the end mark ends on a whole
#      byte: it adds a byte of zeros there
#   2  random data of mixed kinds: zxing-cpp, zbar
#      and OpenCV read it back from a picture
#   3  the picture that toImage and png.encode
#      write reads back
import os
import random
import subprocess
import sys
import tempfile

import cv2
import numpy as np
import segno
import zxingcpp
from pyzbar import pyzbar
from qrcodegen import QrCode, QrSegment

LEVELS = "LMQH"
DIGITS = "0123456789"
ALNUM = "ABCDEFGHIJKLMNOPQRSTUVWXYZ $%*+-./:"
LOWER = "abcdefghijklmnopqrstuvwxyz_,;!?"
UTF8 = "éőűßñ€漢字仮名π✓😀"


def run(driver, cases, folder):
    path = os.path.join(folder, "cases")
    with open(path, "w") as f:
        for level, version, mask, data in cases:
            f.write(f"{level} {version} {mask} {data.hex()}\n")
    out = subprocess.run([driver, "grids", path], check=True,
                         capture_output=True, text=True).stdout
    results = []
    for line in out.splitlines():
        if line == "tooLong":
            results.append(None)
            continue
        version, mask, bits = line.split(" ")
        side = int(version) * 4 + 17
        grid = np.array([int(b) for b in bits], dtype=np.uint8)
        results.append((int(version), int(mask),
                        grid.reshape(side, side)))
    assert len(results) == len(cases)
    return results


def picture(grid, scale=4, quiet=4):
    padded = np.pad(grid, quiet)
    image = np.where(padded == 1, 0, 255).astype(np.uint8)
    return np.repeat(np.repeat(image, scale, 0), scale, 1)


ECC = {"L": QrCode.Ecc.LOW, "M": QrCode.Ecc.MEDIUM,
       "Q": QrCode.Ecc.QUARTILE, "H": QrCode.Ecc.HIGH}


def theirs(data, level, version, mask, mode):
    if mode == "numeric":
        segment = QrSegment.make_numeric(data.decode())
    elif mode == "alphanumeric":
        segment = QrSegment.make_alphanumeric(data.decode())
    else:
        segment = QrSegment.make_bytes(data)
    q = QrCode.encode_segments([segment], ECC[level], version,
                               version, mask, False)
    side = q.get_size()
    grid = [[1 if q.get_module(x, y) else 0 for x in range(side)]
            for y in range(side)]
    return q.get_mask(), np.array(grid, dtype=np.uint8)


def against_nayuki(driver, folder, rng):
    cases, modes = [], []
    for version in range(1, 41):
        for level in LEVELS:
            mode, signs = rng.choice([
                ("numeric", DIGITS),
                ("alphanumeric", ALNUM[10:]),
                ("byte", LOWER)])
            # most of what the version holds
            full = segno_capacity(version, level, mode, signs)
            size = rng.choice([full, rng.randint(full // 2, full)])
            data = "".join(rng.choice(signs)
                           for _ in range(size)).encode()
            # one mask by name, and one that is chosen
            cases.append((level, version, rng.randrange(8), data))
            modes.append(mode)
            cases.append((level, version, -1, data))
            modes.append(mode)
    bad = 0
    chosen = same = 0
    for case, mode, result in zip(cases, modes,
                                  run(driver, cases, folder)):
        level, version, mask, data = case
        if result is None:
            bad += 1
            print("not made:", level, version, mode, len(data))
            continue
        # with the mask we took, the modules are the same
        _, want = theirs(data, level, version, result[1], mode)
        if not np.array_equal(result[2], want):
            bad += 1
            print("differs:", level, version, mask, mode, len(data))
        if mask < 0:
            chosen += 1
            best, _ = theirs(data, level, version, -1, mode)
            same += best == result[1]
    print(f"qrcodegen: {len(cases)} symbols, {bad} differ; "
          f"the same mask chosen for {same} of {chosen}")
    return bad


def segno_capacity(version, level, mode, signs):
    low, high = 1, 7089
    while low < high:
        mid = (low + high + 1) // 2
        try:
            segno.make(signs[-1] * mid, error=level, version=version,
                       mode=mode, mask=0, boost_error=False,
                       micro=False)
            low = mid
        except segno.DataOverflowError:
            high = mid - 1
    return low


def random_text(rng):
    size = rng.choice([1, 2, 3, 5, 10, 20, 40, 80, 150, 300])
    size = rng.randint(1, size)
    out = ""
    while len(out) < size:
        signs = rng.choice([DIGITS, ALNUM, LOWER, UTF8])
        run_of = rng.choice([1, 2, 4, 8, 16, 30])
        out += "".join(rng.choice(signs) for _ in range(run_of))
    return out[:size]


def read_back(driver, folder, rng, count):
    cases = [(rng.choice(LEVELS), 0, -1, random_text(rng).encode())
             for _ in range(count)]
    results = run(driver, cases, folder)
    missed = {"zxing": 0, "zbar": 0, "opencv": 0}
    none = 0
    wrong = 0
    opencv = cv2.QRCodeDetector()
    for (level, _, _, data), result in zip(cases, results):
        if result is None:
            wrong += 1
            continue
        image = picture(result[2])
        found = zxingcpp.read_barcodes(
            image, formats=zxingcpp.BarcodeFormat.QRCode)
        if not found or bytes(found[0].bytes) != data:
            missed["zxing"] += 1
        text = data.decode()
        seen = pyzbar.decode(image,
                             symbols=[pyzbar.ZBarSymbol.QRCODE])
        # zbar guesses a charset for bytes that are
        # not ASCII, so its text is compared for
        # ASCII alone
        if not seen or (data.isascii() and seen[0].data != data):
            missed["zbar"] += 1
        got, _, _ = opencv.detectAndDecode(image)
        if got != text:
            missed["opencv"] += 1
        # a symbol that no reader can read
        if (not found or bytes(found[0].bytes) != data) and (
                not seen or seen[0].data != data) and got != text:
            none += 1
    print(f"read back: {count} texts, not read by {missed}, "
          f"by no reader {none}, not made {wrong}")
    return missed["zxing"] + none + wrong


def written_picture(driver, folder, rng):
    bad = 0
    for i in range(20):
        data = random_text(rng).encode()
        path = os.path.join(folder, f"{i}.png")
        subprocess.run([driver, "png", rng.choice(LEVELS), data.hex(),
                        path], check=True)
        image = cv2.imread(path, cv2.IMREAD_GRAYSCALE)
        found = zxingcpp.read_barcodes(image)
        if not found or bytes(found[0].bytes) != data:
            bad += 1
    print(f"pictures: 20 files, {bad} not read")
    return bad


def main():
    driver = os.path.abspath(sys.argv[1])
    count = int(sys.argv[2]) if len(sys.argv) > 2 else 1000
    rng = random.Random(int(sys.argv[3]) if len(sys.argv) > 3 else 1)
    with tempfile.TemporaryDirectory() as folder:
        bad = against_nayuki(driver, folder, rng)
        bad += read_back(driver, folder, rng, count)
        bad += written_picture(driver, folder, rng)
    sys.exit(1 if bad else 0)


main()
