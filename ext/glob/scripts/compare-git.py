#!/usr/bin/env python3
# ext/glob/scripts/compare-git.py [cases] [seed]
# Compares the walk with gitignore rules to real
# git: random trees with random .gitignore files,
# the files that `git ls-files -o
# --exclude-standard` lists against those that
# `walk(gitignore: true)` yields. SNDL=path names
# the tool (default out/p9/sndl). Run from the
# root of the repository, on Linux or macOS.
import os
import random
import shutil
import subprocess
import sys
import tempfile

CASES = int(sys.argv[1]) if len(sys.argv) > 1 else 2000
SEED = int(sys.argv[2]) if len(sys.argv) > 2 else 1
SNDL = os.path.realpath(os.environ.get("SNDL", "out/p9/sndl"))

NAMES = ["a", "b", "c", "ab", "ba", "a.o", "b.o", ".a", "A", "é",
         "a b", "a ", "#a", "!a", "[a]", "a*", "a?", "x-y", "a\\b"]
ATOMS = ["a", "a", "b", "b", "c", "ab", ".o", ".", "A", "é", " ",
         "*", "*", "*", "**", "**", "?", "/", "/", "/", "[ab]",
         "[!a]", "[^b]", "[a-c]", "[[:alpha:]]", "[[:punct:]]",
         "**/", "/**", "[\\]]", "[a\\-c]", "[z-a]", "[[:upper:]]",
         "[[:digit:][:space:]]", "[[:x:]]", "[[]", "[]a]", "[a-]", "[", "]", "\\", "\\*", "\\ ", "-", "#", "!"]

APP = """// src/app/main.sndl
import std/fs
import std/fs { Fs, Path }
import ext/glob { glob }

fn main(args: List<Str>) =
  with Fs = fs.hostFs
  let g = glob("**", hidden: true,
               ignoreCase: false) orelse return
  for root in args
    print("== {root}")
    for p in g.walk(fs.path(root), gitignore: true)
      print("{p}")
    on io(e) => print("io error")
"""


def line(rng):
    s = "".join(rng.choice(ATOMS) for _ in range(rng.randint(1, 5)))
    r = rng.random()
    if r < 0.2:
        s = "!" + s
    elif r < 0.25:
        s = "#" + s
    if rng.random() < 0.15:
        s += "/"
    if rng.random() < 0.1:
        s = "/" + s
    if rng.random() < 0.05:
        s += " "
    return s


def ignore_text(rng):
    end = "\r\n" if rng.random() < 0.1 else "\n"
    return "".join(line(rng) + end for _ in range(rng.randint(1, 5)))


def fill(rng, d, depth):
    for name in rng.sample(NAMES, rng.randint(1, 6)):
        p = os.path.join(d, name)
        if depth < 3 and rng.random() < 0.4:
            os.mkdir(p)
            fill(rng, p, depth + 1)
        else:
            open(p, "w").close()
    if rng.random() < (0.9 if depth == 0 else 0.25):
        with open(os.path.join(d, ".gitignore"), "w",
                  encoding="utf-8", newline="") as f:
            f.write(ignore_text(rng))


def main():
    rng = random.Random(SEED)
    tmp = tempfile.mkdtemp()
    env = dict(os.environ, HOME=tmp, XDG_CONFIG_HOME=tmp,
               GIT_CONFIG_NOSYSTEM="1")
    try:
        app = os.path.join(tmp, "app")
        os.makedirs(os.path.join(app, "src", "app"))
        with open(os.path.join(app, "package.toml"), "w") as f:
            f.write('[package]\nname = "local/app"\nversion = "0.1.0"\n'
                    'kind = "app"\n\n[dependencies]\n"std/fs" = "0.1"\n'
                    '"ext/glob" = { version = "0.2", allow = ["Fs"] }\n')
        with open(os.path.join(app, "src", "app", "main.sndl"), "w") as f:
            f.write(APP)
        build = dict(os.environ, SNDL_CONFIG="",
                     SNDL_HOME=os.getcwd())
        subprocess.run([SNDL, "build"], cwd=app, env=build, check=True)
        exe = os.path.join(app, "out", "bin", "app")

        roots = []
        for i in range(CASES):
            d = os.path.join(tmp, "case%d" % i)
            os.mkdir(d)
            subprocess.run(["git", "init", "-q", d], env=env, check=True)
            shutil.rmtree(os.path.join(d, ".git", "hooks"))
            fill(rng, d, 0)
            if rng.random() < 0.2:
                os.makedirs(os.path.join(d, ".git", "info"), exist_ok=True)
                with open(os.path.join(d, ".git", "info", "exclude"), "w",
                          encoding="utf-8") as f:
                    f.write(ignore_text(rng))
            if rng.random() < 0.1:
                os.symlink("..", os.path.join(d, "link"))
            roots.append(d)

        ours = {}
        for k in range(0, len(roots), 500):
            out = subprocess.run([exe] + roots[k:k + 500], check=True,
                                 capture_output=True).stdout
            here = None
            for row in out.split(b"\n"):
                if row.startswith(b"== "):
                    here = row[3:].decode()
                    ours[here] = set()
                elif row:
                    text = row.decode("utf-8", "replace")
                    ours[here].add(os.path.relpath(text, here))

        bad = listed = total = 0
        for d in roots:
            out = subprocess.run(
                ["git", "-C", d, "-c", "core.ignorecase=false",
                 "ls-files", "-z", "-o", "--exclude-standard"],
                env=env, check=True, capture_output=True).stdout
            git = {n.decode() for n in out.split(b"\0") if n}
            every = sum(len(fs) for top, _, fs in os.walk(d)
                        if ".git" not in top.split(os.sep))
            total += every
            listed += len(git)
            if git != ours[d]:
                bad += 1
                if bad <= 8:
                    print("differs:", d)
                    print("  only git:", sorted(git - ours[d]))
                    print("  only walk:", sorted(ours[d] - git))
                    for top, _, fs in os.walk(d):
                        for n in fs:
                            p = os.path.join(top, n)
                            if n == ".gitignore" or p.endswith("info/exclude"):
                                with open(p, "rb") as f:
                                    print("  %s: %r" % (p[len(d):], f.read()))
        print("compare-git: %d trees, %d files, %d kept by git, %d differ"
              % (len(roots), total, listed, bad))
        return 1 if bad else 0
    finally:
        if "KEEP" not in os.environ:
            shutil.rmtree(tmp)


sys.exit(main())
