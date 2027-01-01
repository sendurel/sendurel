#!/usr/bin/env python3
# tools/ci/libraries.py <command>
# The built libraries of the native packages, which
# dist/release/LIBRARIES names. Run from the root.
#
#   id               the tag of the set that fits the
#                    source of this tree
#   list             a row "<package> <target>..." for
#                    each package that the tree has
#   fetch <target>   puts the libraries of a target in
#                    ext/<name>/native/<target>/, each
#                    checked against its sha256. A file
#                    with another sha256 stops with 1.
#                    Nothing is fetched while `set` is
#                    not the tag of this tree, or a row
#                    has no sha256 yet: the packages
#                    then lack their library, and the
#                    suite leaves their tests out.
#                    A library that is there and is not
#                    the published one is replaced by
#                    it. Where none is fetched it
#                    stays, with a warning: it was
#                    built here.
#   strip <folder> <target>
#                    in the staged copy of an archive,
#                    removes each library that is not
#                    the published one of the target
#   check            fails when a fetch would leave a
#                    library out, as before a release
#   gather <folder>  copies the libraries that the
#                    build scripts made into a folder,
#                    under the names of a set, with the
#                    files SET and ROWS
#   rows             after a set is published: takes
#                    its ROWS and writes `set` and the
#                    rows into dist/release/LIBRARIES
#
# A library is ext/<name>/native/<target>/lib<lib>.a
# in the tree and <name>-<target>.a in a set.
import hashlib
import os
import re
import shutil
import subprocess
import sys

FILE = "dist/release/LIBRARIES"
# what builds every library: the workflow, the
# version of Rust and the tools from PyPI
BUILDERS = [".github/workflows/libraries.yml",
            "tools/ci/libraries-rust.txt",
            "tools/ci/libraries-tools.txt"]
# what a library is built from, in a package
PINNED = ["package.toml", "scripts/build.sh", "scripts/prepare.sh"]


BUILD = [""]


def read():
    repo, name, rows = "", "", []
    with open(FILE, encoding="utf-8") as f:
        for line in f:
            w = line.split()
            if not w or w[0].startswith("#"):
                continue
            if w[0] == "repo" and len(w) == 2:
                repo = w[1]
            elif w[0] == "set" and len(w) == 2:
                name = w[1]
            elif w[0] == "build" and len(w) == 2 and w[1].isdigit():
                BUILD[0] = w[1]
            elif len(w) == 3 and re.fullmatch(r"ext/[a-z0-9-]+", w[0]) \
                    and re.fullmatch(r"[a-z0-9-]+", w[1]) \
                    and re.fullmatch(r"-|[0-9a-f]{64}", w[2]):
                rows.append(tuple(w))
            else:
                sys.exit("libraries: %s: a line is not read: %s"
                         % (FILE, line.strip()))
    if not repo or not name or not BUILD[0]:
        sys.exit("libraries: %s lacks repo, set or build" % FILE)
    return repo, name, rows


def here(rows):
    # the packages of the rows that this tree has
    return sorted({p for p, t, h in rows
                   if os.path.isfile(p + "/package.toml")})


def sources(package):
    out = [package + "/" + f for f in PINNED
           if os.path.isfile(package + "/" + f)]
    for root, dirs, files in os.walk(package + "/source"):
        dirs[:] = sorted(d for d in dirs
                         if not (root == package + "/source"
                                 and d == "target"))
        out += [os.path.join(root, f) for f in files]
    return sorted(p.replace(os.sep, "/") for p in out)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for part in iter(lambda: f.read(1 << 20), b""):
            h.update(part)
    return h.hexdigest()


def add(h, path):
    with open(path, "rb") as f:
        data = f.read().replace(b"\r\n", b"\n")
    h.update(("%s %s\n" % (
        path, hashlib.sha256(data).hexdigest())).encode())


def set_id(rows):
    # over what builds, the pinned files of each
    # package and the targets asked of it; line ends
    # do not count
    h = hashlib.sha256()
    h.update(("build %s\n" % BUILD[0]).encode())
    for path in BUILDERS:
        add(h, path)
    for p in here(rows):
        targets = sorted(t for q, t, x in rows if q == p)
        h.update(("%s %s\n" % (p, " ".join(targets))).encode())
        for path in sources(p):
            add(h, path)
    return "libraries-" + h.hexdigest()[:16]


def lib_name(package):
    with open(package + "/package.toml", encoding="utf-8") as f:
        m = re.search(r'^lib\s*=\s*"([A-Za-z0-9_+.-]+)"', f.read(), re.M)
    if not m:
        sys.exit("libraries: %s/package.toml names no lib" % package)
    return "lib%s.a" % m.group(1)


def in_tree(package, target):
    return "%s/native/%s/%s" % (package, target, lib_name(package))


def in_set(package, target):
    return "%s-%s.a" % (package.split("/")[1], target)


def download(repo, tag, name, to):
    url = "https://github.com/%s/releases/download/%s/%s" % (repo, tag, name)
    got = subprocess.run(["curl", "-fsSL", "--retry", "5", "-o", to, url])
    return got.returncode == 0


def lacking(rows, name, target):
    # why a fetch leaves a library out
    fits = set_id(rows)
    out = []
    for p, t, h in rows:
        if not os.path.isfile(p + "/package.toml") \
                or target not in (None, t):
            continue
        if name != fits:
            out.append("%s: the set %s is not built from this source, "
                       "whose set is %s" % (p, name, fits))
            break
        if h == "-":
            out.append("%s: no sha256 yet for %s" % (p, t))
    return out


def published(rows, name, p, t, h):
    # whether the file in the tree is the one of the row
    to = in_tree(p, t)
    return name == set_id(rows) and h != "-" \
        and os.path.isfile(to) and sha256(to) == h


def fetch(target):
    repo, name, rows = read()
    if not any(t == target for p, t, h in rows):
        sys.exit("libraries: %s names no target %s" % (FILE, target))
    why = lacking(rows, name, target)
    for text in why:
        print("libraries: not fetched: " + text)
        if os.environ.get("GITHUB_ACTIONS"):
            print("::warning title=A built library is not tested::%s. "
                  "The packages over it are left out of the suite until "
                  "the set is published and %s names it" % (text, FILE))
    for p, t, h in rows:
        if t == target and os.path.isfile(p + "/package.toml") \
                and os.path.isfile(in_tree(p, t)) \
                and not published(rows, name, p, t, h):
            print("libraries: WARNING: %s is there and is not a published "
                  "library: it was built here, or is an older one"
                  % in_tree(p, t))
    if name != set_id(rows):
        return
    for p, t, h in rows:
        if t != target or h == "-" \
                or not os.path.isfile(p + "/package.toml"):
            continue
        to = in_tree(p, target)
        if os.path.isfile(to) and sha256(to) == h:
            print("libraries: %s is there" % to)
            continue
        os.makedirs(os.path.dirname(to), exist_ok=True)
        part = to + ".part"
        if not download(repo, name, in_set(p, target), part):
            if os.path.isfile(part):
                os.remove(part)
            sys.exit("libraries: %s of the set %s is not fetched"
                     % (in_set(p, target), name))
        got = sha256(part)
        if got != h:
            os.remove(part)
            sys.exit("libraries: %s of the set %s has the sha256 %s, not %s"
                     % (in_set(p, target), name, got, h))
        os.replace(part, to)
        print("libraries: %s, %d bytes" % (to, os.path.getsize(to)))


def check():
    repo, name, rows = read()
    why = lacking(rows, name, None)
    for text in why:
        print("libraries: " + text)
    if why:
        sys.exit(1)


def strip(folder, target):
    # in the staged copy of an archive: only the
    # published libraries of its target stay
    repo, name, rows = read()
    for p in here(rows):
        at = "%s/%s/native" % (folder, p)
        if not os.path.isdir(at):
            continue
        for d in sorted(os.listdir(at)):
            if d != target:
                shutil.rmtree("%s/%s" % (at, d))
        for q, t, h in rows:
            if q != p or t != target:
                continue
            staged = "%s/%s/%s" % (at, t, lib_name(p))
            if os.path.isfile(staged) and not (
                    name == set_id(rows) and h == sha256(staged)):
                print("libraries: left out of the archive: %s is not "
                      "the published library" % in_tree(p, t))
                os.remove(staged)
        if os.path.isdir("%s/%s" % (at, target)) \
                and not os.listdir("%s/%s" % (at, target)):
            shutil.rmtree("%s/%s" % (at, target))


def gather(folder):
    repo, name, rows = read()
    os.makedirs(folder, exist_ok=True)
    out = []
    for p, t, h in rows:
        if not os.path.isfile(p + "/package.toml"):
            continue
        src = in_tree(p, t)
        if not os.path.isfile(src):
            sys.exit("libraries: %s is not built" % src)
        shutil.copyfile(src, "%s/%s" % (folder, in_set(p, t)))
        out.append("%s %s %s" % (p, t, sha256(src)))
    with open(folder + "/SET", "w", encoding="utf-8", newline="\n") as f:
        f.write(set_id(rows) + "\n")
    with open(folder + "/ROWS", "w", encoding="utf-8", newline="\n") as f:
        f.write("set %s\n%s\n" % (set_id(rows), "\n".join(out)))
    print(open(folder + "/ROWS", encoding="utf-8").read(), end="")


def take_rows():
    repo, name, rows = read()
    tag = set_id(rows)
    tmp = FILE + ".rows"
    if not download(repo, tag, "ROWS", tmp):
        sys.exit("libraries: the set %s is not published" % tag)
    with open(tmp, encoding="utf-8") as f:
        got = [line.split() for line in f if line.split()]
    os.remove(tmp)
    new = {(w[0], w[1]): w[2] for w in got[1:] if len(w) == 3
           and re.fullmatch(r"[0-9a-f]{64}", w[2])}
    known = {(p, t) for p, t, h in rows}
    if got[:1] != [["set", tag]] or len(new) != len(got) - 1 \
            or not set(new) <= known:
        sys.exit("libraries: ROWS of %s is not read" % tag)
    lack = ["%s %s" % (p, t) for p, t, h in rows
            if os.path.isfile(p + "/package.toml") and (p, t) not in new]
    if lack:
        sys.exit("libraries: ROWS of %s has no line for %s"
                 % (tag, ", ".join(lack)))
    out = []
    with open(FILE, encoding="utf-8") as f:
        for line in f:
            w = line.split()
            if len(w) == 2 and w[0] == "set":
                line = "set %s\n" % tag
            elif len(w) == 3 and (w[0], w[1]) in new:
                line = "%s %s %s\n" % (w[0], w[1], new[(w[0], w[1])])
            out.append(line)
    with open(FILE, "w", encoding="utf-8", newline="\n") as f:
        f.write("".join(out))
    print("libraries: %s names %s, with %d rows" % (FILE, tag, len(new)))


def main(args):
    if args == ["id"]:
        print(set_id(read()[2]))
    elif args == ["list"]:
        rows = read()[2]
        for p in here(rows):
            print(p, " ".join(t for q, t, h in rows if q == p))
    elif len(args) == 2 and args[0] == "fetch":
        fetch(args[1])
    elif args == ["check"]:
        check()
    elif len(args) == 3 and args[0] == "strip":
        strip(args[1], args[2])
    elif len(args) == 2 and args[0] == "gather":
        gather(args[1])
    elif args == ["rows"]:
        take_rows()
    else:
        sys.exit("usage: libraries.py id | list | fetch <target> | check "
                 "| strip <folder> <target> | gather <folder> | rows")


main(sys.argv[1:])
