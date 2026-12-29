# std/crypto/scripts/vectors.py
#   <wycheproof> <nist> > std/crypto/data/vectors.txt
#   --all <wycheproof> <nist>
#   --random <count> <seed>
# Writes test vectors for crypto.cipher and
# crypto.kdf, one on a line, its parts split by a
# space, bytes as hex and `-` for none. Run with
# python3 -I.
#
#   seal|forged <where> <cipher> <key> <nonce>
#     <extra> <plain> <sealed>
#   hkdf <where> <hash> <secret> <salt> <info>
#     <size> <key>
#   pbkdf2 <where> <hash> <password> <salt>
#     <rounds> <size> <key>
#
# The first form makes data/vectors.txt: every case
# of Wycheproof that fits, and of NIST's files for
# GCM the first one of each pair of sizes, and the
# first forged one. <wycheproof> is a checkout of
# https://github.com/C2SP/wycheproof, under the
# Apache License 2.0, data/vectors-LICENSE. <nist> is
# the folder ciphers/AES/GCM of the Python package
# cryptography_vectors, which holds the .rsp files
# NIST published. A case that does not fit has a nonce
# that is not 12 bytes, a tag that is not 16, or a key
# of 24 bytes.
#
# --all writes every case of both that fits: the rest of
# NIST's, and PBKDF2, whose cases take 4096 rounds and
# more, too many for the interpreter. --random makes cases with OpenSSL, through the Python package
# cryptography.
import json
import os
import random
import sys


def h(b):
    return b if b else "-"


def nist(folder, every):
    for size, name in ((128, "aes128"), (256, "aes256")):
        for kind in ("EncryptExtIV", "Decrypt"):
            path = os.path.join(folder, "gcm%s%d.rsp" % (kind, size))
            sizes, case, seen = {}, {}, set()
            for line in open(path):
                line = line.strip()
                if line.startswith("[") and "=" in line:
                    k, v = line[1:-1].split(" = ")
                    sizes[k] = int(v)
                    continue
                if line.startswith("Count"):
                    case = {"FAIL": False}
                if line == "FAIL":
                    case["FAIL"] = True
                if " =" in line:
                    k, _, v = line.partition(" =")
                    case[k] = v.strip()
                # the last line of a case
                if not (line == "FAIL" or line.startswith(
                        "PT" if kind == "Decrypt" else "Tag")):
                    continue
                if sizes["IVlen"] != 96 or sizes["Taglen"] != 128:
                    continue
                form = "forged" if case["FAIL"] else "seal"
                key = (sizes["PTlen"], sizes["AADlen"], form)
                if key in seen and not every:
                    continue
                seen.add(key)
                yield " ".join([
                    form, "nist:%s%d:%d:%d:%s" % (
                        kind, size, sizes["PTlen"], sizes["AADlen"],
                        case["Count"]),
                    name, case["Key"], case["IV"], h(case["AAD"]),
                    h(case.get("PT", "")), case["CT"] + case["Tag"]])


def groups(folder, name):
    path = os.path.join(folder, "testvectors_v1", name + "_test.json")
    for g in json.load(open(path))["testGroups"]:
        for t in g["tests"]:
            yield g, t


def wycheproof(folder, every):
    for f in ("aes_gcm", "chacha20_poly1305"):
        for g, t in groups(folder, f):
            if g["ivSize"] != 96 or g["tagSize"] != 128 or g["keySize"] == 192:
                continue
            name = "chacha" if f[0] == "c" else "aes%d" % g["keySize"]
            form = "forged" if t["result"] == "invalid" else "seal"
            yield " ".join([
                form, "wycheproof:%s:%d" % (f, t["tcId"]), name, t["key"],
                t["iv"], h(t["aad"]), h(t["msg"]), t["ct"] + t["tag"]])
    for name in ("sha256", "sha512"):
        for g, t in groups(folder, "hkdf_" + name):
            # a key too long is a bug, not a value
            if t["result"] == "invalid":
                continue
            yield " ".join([
                "hkdf", "wycheproof:hkdf_%s:%d" % (name, t["tcId"]), name,
                h(t["ikm"]), h(t["salt"]), h(t["info"]), str(t["size"]),
                h(t["okm"])])
        if not every:
            continue
        for g, t in groups(folder, "pbkdf2_hmac" + name):
            if t["result"] == "invalid":
                continue
            yield " ".join([
                "pbkdf2", "wycheproof:pbkdf2_%s:%d" % (name, t["tcId"]), name,
                h(t["password"]), h(t["salt"]), str(t["iterationCount"]),
                str(t["dkLen"]), h(t["dk"])])


def made(count, seed):
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.ciphers import aead
    from cryptography.hazmat.primitives.kdf.hkdf import HKDF
    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
    r = random.Random(seed)
    for i in range(count):
        where = "random:%d:%d" % (seed, i)
        name = r.choice(["aes128", "aes256", "chacha"])
        key = r.randbytes(16 if name == "aes128" else 32)
        # runs of ones make the carries go far
        if r.random() < 0.1:
            key = b"\xff" * len(key)
        nonce = r.randbytes(12)
        size = r.choice([r.randrange(80), r.randrange(1000), r.randrange(5000)])
        plain = r.randbytes(size) if r.random() < 0.8 else b"\xff" * size
        extra = r.randbytes(r.choice([0, r.randrange(40), r.randrange(300)]))
        c = (aead.ChaCha20Poly1305 if name == "chacha" else aead.AESGCM)(key)
        box = bytearray(c.encrypt(nonce, plain, extra))
        form = "seal"
        if r.random() < 0.2:
            form = "forged"
            box[r.randrange(len(box))] ^= 1 << r.randrange(8)
        yield " ".join([form, where, name, key.hex(), nonce.hex(),
                        h(extra.hex()), h(plain.hex()), box.hex()])
        if i % 10 == 0:
            name = r.choice(["sha256", "sha512"])
            a = hashes.SHA256() if name == "sha256" else hashes.SHA512()
            s, salt = r.randbytes(r.randrange(200)), r.randbytes(r.randrange(200))
            info, n = r.randbytes(r.randrange(100)), r.randrange(1, 400)
            yield " ".join(["hkdf", where, name, h(s.hex()), h(salt.hex()),
                            h(info.hex()), str(n),
                            HKDF(a, n, salt, info).derive(s).hex()])
            rounds = r.randrange(1, 50)
            yield " ".join(["pbkdf2", where, name, h(s.hex()), h(salt.hex()),
                            str(rounds), str(n),
                            PBKDF2HMAC(a, n, salt, rounds).derive(s).hex()])


a = sys.argv[1:]
if a[0] == "--all":
    out = [*nist(a[2], True), *wycheproof(a[1], True)]
elif a[0] == "--random":
    out = made(int(a[1]), int(a[2]))
else:
    out = [*nist(a[1], False), *wycheproof(a[0], False)]
for line in out:
    print(line)
