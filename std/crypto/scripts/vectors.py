# std/crypto/scripts/vectors.py
#   <wycheproof> <nist> <blake3>
#     > std/crypto/data/vectors.txt
#   --all <wycheproof> <nist> <blake3>
#   --random <count> <seed>
# Writes test vectors for std/crypto, one on a line,
# its parts split by a space, bytes as hex and `-` for
# none. Run with python3 -I.
#
#   seal|forged <where> <cipher> <key> <nonce>
#     <extra> <plain> <sealed>
#   hkdf <where> <hash> <secret> <salt> <info>
#     <size> <key>
#   pbkdf2 <where> <hash> <password> <salt>
#     <rounds> <size> <key>
#   hash <where> <hash> <message> <digest>
#   hmac <where> <hash> <key> <message> <code>
#   blake3keyed <where> <key> <size> <code>: the
#     message is the bytes 0 to 250, again and again
#   x25519 <where> <secret> <public> <shared>, and
#     `bad` for a public key that is refused
#   signs <where> <secret> <public> <message>
#     <signature>
#   verify <where> <public> <message> <signature>
#     <true or false>
#   argon2id <where> <password> <salt> <key> <extra>
#     <memory> <passes> <lanes> <size> <key>
#
# The first form makes data/vectors.txt: every case
# of Wycheproof that fits, and of NIST's files for
# GCM the first one of each pair of sizes, and the
# first forged one. <wycheproof> is a checkout of
# https://github.com/C2SP/wycheproof, under the
# Apache License 2.0, data/vectors-LICENSE. <nist> is
# the Python package cryptography_vectors, which holds
# the .rsp files NIST published and the vectors of the
# RFCs 1321, 4231, 7748 and 9106, and the file
# sign.input of the authors of Ed25519, whose first
# lines are in RFC 8032. <blake3> is test_vectors.json
# of the authors of BLAKE3. A case that does not fit
# has a nonce that is not 12 bytes, a tag that is not
# 16, or a key of 24 bytes. Of the hashes and of the
# keys the first form takes a few of each kind, since
# the interpreter is slow.
#
# Wycheproof leaves some signatures open, under a public
# key that no honest side makes. For those the answer of
# OpenSSL counts, so this needs the Python package
# cryptography. A public key of small order is the one
# exception: OpenSSL takes it, and std/crypto does not.
#
# --all writes every case of both that fits: the rest of
# NIST's, and PBKDF2, whose cases take 4096 rounds and
# more, too many for the interpreter. --random makes
# cases with OpenSSL, through cryptography.
import json
import os
import random
import sys


def h(b):
    return b if b else "-"


def nist(folder, every):
    folder = os.path.join(folder, "ciphers", "AES", "GCM")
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


# The cases of a file with lines `Name = value`, after
# which an empty line stands.
def cases(*path):
    case = {}
    for line in [*open(os.path.join(*path)), ""]:
        line = line.strip()
        if line and line[0] not in "#[":
            k, _, v = line.partition(" =")
            case[k] = v.strip()
        elif not line and len(case) > 1:
            yield case
            case = {}
        elif not line:
            case = {}


def hashes_of(folder, every):
    files = [("md5", "MD5", "rfc-1321.txt", 64)]
    for name, group, block in (
            ("sha384", "SHA2", 128), ("sha3_224", "SHA3", 144),
            ("sha3_256", "SHA3", 136), ("sha3_384", "SHA3", 104),
            ("sha3_512", "SHA3", 72)):
        for kind in ("ShortMsg", "LongMsg") if every else ("ShortMsg",):
            files.append((name, group, name.upper() + kind + ".rsp", block))
    for name, group, file, block in files:
        for c in cases(folder, "hashes", group, file):
            n = int(c["Len"]) // 8
            # the ends of a message around a block, and
            # some others
            if not every and name != "md5" and n % 32 != 1 and (
                    n not in (0, block - 18, block - 17, block - 16,
                              block - 2, block - 1, block)):
                continue
            yield " ".join(["hash", "%s:%d" % (file, n), name,
                            h(c["Msg"][:2 * n]), c["MD"]])


def hmacs(wyche, folder, every):
    for name in ("sha256", "sha512"):
        for i, c in enumerate(cases(folder, "HMAC", "rfc-4231-%s.txt" % name)):
            yield " ".join(["hmac", "rfc4231:%d" % (i + 1), name,
                            c["Key"], c["Msg"], c["MD"]])
        for g, t in groups(wyche, "hmac_" + name) if every else ():
            if t["result"] == "valid" and g["tagSize"] == int(name[3:]):
                yield " ".join([
                    "hmac", "wycheproof:hmac_%s:%d" % (name, t["tcId"]), name,
                    h(t["key"]), h(t["msg"]), t["tag"]])


def blake3(path):
    j = json.load(open(path))
    for c in j["cases"]:
        yield " ".join(["blake3keyed", "blake3:%d" % c["input_len"],
                        j["key"].encode().hex(), str(c["input_len"]),
                        c["keyed_hash"][:64]])


def x25519(wyche, folder, every):
    path = "asymmetric", "X25519", "rfc7748.txt"
    for c in cases(folder, *path):
        yield " ".join(["x25519", "rfc7748:" + c["COUNT"], c["INPUT_SCALAR"],
                        c["INPUT_U"], c["OUTPUT_U"]])
    seen = set()
    for _, t in groups(wyche, "x25519"):
        kind = t["result"], *sorted(t["flags"])
        if kind in seen and not every:
            continue
        seen.add(kind)
        yield " ".join([
            "x25519", "wycheproof:x25519:%d" % t["tcId"], t["private"],
            t["public"], t["shared"] if int(t["shared"], 16) else "bad"])


def openssl_verifies(key, msg, sig):
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives.asymmetric import ed25519
    k = ed25519.Ed25519PublicKey.from_public_bytes(bytes.fromhex(key))
    try:
        k.verify(bytes.fromhex(sig), bytes.fromhex(msg))
    except InvalidSignature:
        return False
    return True


# y of the points whose order is 1, 2, 4 or 8. The highest
# bit of a key is the sign of x.
SMALL_ORDER = {
    1, 2**255 - 20, 0, 2**255 - 19, 2**255 - 18,
    int.from_bytes(bytes.fromhex("26e8958fc2b227b045c3f489f2ef98f0"
                                 "d5dfac05d3c63339b13802886d53fc05"), "little"),
    int.from_bytes(bytes.fromhex("c7176a703d4dd84fba3c0b760d10670f"
                                 "2a2053fa2c39ccc64ec7fd7792ac037a"), "little"),
}


def small_order(key):
    y = int.from_bytes(bytes.fromhex(key), "little") % 2**255
    return y in SMALL_ORDER


def ed25519(wyche, folder, every):
    path = os.path.join(folder, "asymmetric", "Ed25519", "sign.input")
    for i, line in enumerate(open(path)):
        seed, key, msg, sig = line.split(":")[:4]
        if every or i in (0, 1, 2, 1023):
            yield " ".join(["signs", "sign.input:%d" % (i + 1), seed[:64], key,
                            h(msg), sig[:128]])
    seen = set()
    for g, t in groups(wyche, "ed25519"):
        kind = t["result"], *t["flags"], len(t["sig"])
        if kind in seen and not every:
            continue
        seen.add(kind)
        key = g["publicKey"]["pk"]
        right = t["result"] == "valid" or t["result"] == "acceptable" and (
            not small_order(key)
            and openssl_verifies(key, t["msg"], t["sig"]))
        yield " ".join([
            "verify", "wycheproof:ed25519:%d" % t["tcId"], key, h(t["msg"]),
            h(t["sig"]), str(right).lower()])


def argon2(folder, every):
    for c in cases(folder, "KDF", "argon2id.txt"):
        if every or int(c["memcost"]) < 1000:
            yield " ".join([
                "argon2id", "rfc9106:" + c["COUNT"], h(c["pass"]), c["salt"],
                h(c.get("secret", "")), h(c.get("ad", "")), c["memcost"],
                c["iter"], c["lanes"], c["length"], c["output"]])


def keys(wyche, folder, blake, every):
    yield from hashes_of(folder, every)
    yield from hmacs(wyche, folder, every)
    yield from blake3(blake)
    yield from x25519(wyche, folder, every)
    yield from ed25519(wyche, folder, every)
    yield from argon2(folder, every)


def made(count, seed):
    from cryptography.hazmat.primitives import hashes, hmac
    from cryptography.hazmat.primitives.asymmetric import ed25519, x25519
    from cryptography.hazmat.primitives.ciphers import aead
    from cryptography.hazmat.primitives.kdf.argon2 import Argon2id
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
            m = hmac.HMAC(s, a)
            m.update(plain)
            yield " ".join(["hmac", where, name, h(s.hex()), h(plain.hex()),
                            m.finalize().hex()])
            name = r.choice(["md5", "sha384", "sha3_224", "sha3_256",
                             "sha3_384", "sha3_512"])
            d = hashes.Hash(getattr(hashes, name.upper())())
            d.update(plain)
            yield " ".join(["hash", where, name, h(plain.hex()),
                            d.finalize().hex()])
            key = r.randbytes(32)
            ours = x25519.X25519PrivateKey.from_private_bytes(key)
            other = r.randbytes(32)
            theirs = x25519.X25519PublicKey.from_public_bytes(other)
            yield " ".join(["x25519", where, key.hex(), other.hex(),
                            ours.exchange(theirs).hex()])
            signs = ed25519.Ed25519PrivateKey.from_private_bytes(key)
            public = signs.public_key().public_bytes_raw().hex()
            sig = bytearray(signs.sign(plain))
            yield " ".join(["signs", where, key.hex(), public,
                            h(plain.hex()), sig.hex()])
            sig[r.randrange(64)] ^= 1 << r.randrange(8)
            yield " ".join(["verify", where, public, h(plain.hex()),
                            sig.hex(), "false"])
            lanes, passes = r.randrange(1, 6), r.randrange(1, 5)
            memory = 8 * lanes + r.randrange(r.choice([9, 3000]))
            salt, n = r.randbytes(r.randrange(8, 80)), r.randrange(4, 200)
            secret = r.randbytes(r.choice([0, 40]))
            t = Argon2id(salt=salt, length=n, iterations=passes, lanes=lanes,
                         memory_cost=memory, ad=info or None,
                         secret=secret or None)
            yield " ".join(["argon2id", where, h(s.hex()), salt.hex(),
                            h(secret.hex()), h(info.hex()), str(memory),
                            str(passes), str(lanes), str(n),
                            t.derive(s).hex()])


a = sys.argv[1:]
if a[0] == "--all":
    out = [*nist(a[2], True), *wycheproof(a[1], True),
           *keys(a[1], a[2], a[3], True)]
elif a[0] == "--random":
    out = made(int(a[1]), int(a[2]))
else:
    out = [*nist(a[1], False), *wycheproof(a[0], False),
           *keys(a[0], a[1], a[2], False)]
for line in out:
    print(line)
