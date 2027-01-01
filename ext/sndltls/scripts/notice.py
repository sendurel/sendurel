#!/usr/bin/env python3
# ext/sndltls/scripts/notice.py
# Writes ext/sndltls/NOTICE: the parts that are linked
# into the library, with their licenses. Needs cargo,
# the crates fetched, a Rust toolchain with its
# documents, and the ziglang package of Python. Run
# from the root after a change of source/Cargo.lock.
import json
import os
import subprocess
import sys

HERE = "ext/sndltls"
TARGETS = ["x86_64-unknown-linux-musl",
           "x86_64-unknown-linux-gnu",
           "aarch64-unknown-linux-musl",
           "aarch64-unknown-linux-gnu",
           "x86_64-pc-windows-gnullvm",
           "aarch64-pc-windows-gnullvm",
           "aarch64-apple-darwin"]
LINE = "-" * 60


def run(*args):
    return subprocess.run(args, check=True, cwd=HERE + "/source",
                          capture_output=True, text=True).stdout


def text(path):
    with open(path, encoding="utf-8") as f:
        return f.read().strip("\n")


def linked():
    names = set()
    for t in TARGETS:
        out = run("cargo", "tree", "--locked", "-e", "normal",
                  "--target", t, "--prefix", "none")
        for row in out.splitlines():
            parts = row.split()
            if len(parts) >= 2 and parts[0] != "sndltls":
                names.add((parts[0], parts[1].lstrip("v")))
    return names


def main():
    import ziglang
    zig = os.path.dirname(ziglang.__file__)
    sysroot = subprocess.run(["rustc", "--print", "sysroot"], check=True,
                             capture_output=True, text=True).stdout.strip()
    rustc = subprocess.run(["rustc", "--version"], check=True,
                           capture_output=True, text=True).stdout.split()[1]
    zigv = subprocess.run([sys.executable, "-m", "ziglang", "version"],
                          check=True, capture_output=True,
                          text=True).stdout.strip()
    meta = json.loads(run("cargo", "metadata", "--locked",
                          "--format-version", "1"))
    want = linked()
    crates = sorted((p for p in meta["packages"]
                     if (p["name"], p["version"]) in want),
                    key=lambda p: p["name"])
    head = [
        "ext/sndltls carries a library, built from the parts",
        "below, that is linked into a program that uses the",
        "package. Such a program carries this text.",
        "",
        "Where a part is offered under one of several",
        "licenses, the text of each is here. The Apache",
        "License 2.0 is printed once, at the end.",
        "",
    ]
    body = []
    apache = False
    for p in crates:
        d = os.path.dirname(p["manifest_path"])
        head.append("  %s %s: %s" % (p["name"], p["version"], p["license"]))
        for f in sorted(os.listdir(d)):
            up = f.upper()
            if not up.startswith(("LICENSE", "LICENCE", "COPYING", "NOTICE")):
                continue
            t = text(os.path.join(d, f))
            if "APACHE" in up:
                apache = True
                continue
            body.append("%s\n%s %s, %s\n%s\n\n%s" % (
                LINE, p["name"], p["version"], f, LINE, t))
    head += [
        "  The standard library of Rust %s: MIT OR Apache-2.0" % rustc,
        "  libunwind of LLVM, from zig %s:" % zigv,
        "    Apache-2.0 WITH LLVM-exception",
        "  The runtime of mingw-w64, from zig %s, in the" % zigv,
        "    library for Windows: ZPL-2.1 and others",
        "",
    ]
    lic = sysroot + "/share/doc/rust/licenses/"
    body.append("%s\nThe standard library of Rust, MIT\n%s\n\n"
                "Copyright (c) The Rust Project Contributors\n\n%s" % (
                    LINE, LINE, text(lic + "MIT.txt")))
    body.append("%s\nlibunwind of LLVM\n%s\n\n%s" % (
        LINE, LINE, text(zig + "/lib/libunwind/LICENSE.TXT")))
    body.append("%s\nThe runtime of mingw-w64\n%s\n\n%s" % (
        LINE, LINE, text(zig + "/lib/libc/mingw/COPYING")))
    if apache:
        body.append("%s\nApache License 2.0\n%s\n\n%s" % (
            LINE, LINE, text(lic + "Apache-2.0.txt")))
    with open(HERE + "/NOTICE", "w", encoding="utf-8") as f:
        f.write("\n".join(head) + "\n" + "\n\n".join(body) + "\n")


main()
