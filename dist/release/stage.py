#!/usr/bin/env python3
# dist/release/stage.py <folder>
# Copies into the folder of an archive what is the
# same for each target: std/, ext/, runtime/, musl for
# both processors, the names of the DLLs of Windows,
# the licenses, and THIRD-PARTY-NOTICES, which it writes from the
# notices in the tree. Run from the root.
#
# dist/release/stage.py --notices [--check]
# writes the THIRD-PARTY-NOTICES at the root of the
# repository, or fails when it is not up to date.
import os
import re
import shutil
import sys

# of a package: its source and pages, not what only
# the repository uses
LEFT_OUT = {"tests", "scripts", "tools", "baselines", "out"}


def copy_package(src, dst):
    for root, dirs, files in os.walk(src):
        dirs[:] = sorted(d for d in dirs if not d.startswith((".", "__"))
                         and not (root == src and d in LEFT_OUT))
        at = os.path.join(dst, os.path.relpath(root, src))
        os.makedirs(at, exist_ok=True)
        for f in files:
            if not f.startswith("."):
                shutil.copyfile(os.path.join(root, f), os.path.join(at, f))
    own_version(os.path.join(dst, "package.toml"))


def text(path):
    with open(path, encoding="utf-8") as f:
        return f.read().replace("\r\n", "\n").rstrip() + "\n"


# an archive has no workspace.toml, so a package that
# takes the version or the license from there gets it
# written out
def own_version(toml):
    for key in ("version", "license"):
        line = re.compile(r'^(%s *= *)"workspace"$' % key, re.M)
        old = text(toml)
        if line.search(old):
            shared = re.search(r'^%s *= *"(.+)"$' % key,
                               text("workspace.toml"), re.M)
            if not shared:
                sys.exit("stage: workspace.toml has no %s for %s" % (key, toml))
            write(toml, line.sub(r'\g<1>"%s"' % shared[1], old))


packages = sorted(p for p in os.listdir("std")
                  if os.path.isfile("std/%s/package.toml" % p)
                  and not p.startswith("."))
# the extended packages, when the tree has any
extras = sorted(p for p in os.listdir("ext")
                if os.path.isfile("ext/%s/package.toml" % p)
                and not p.startswith(".")) if os.path.isdir("ext") else []


def stage(to):
    for p in packages:
        copy_package("std/" + p, "%s/std/%s" % (to, p))
    for p in extras:
        copy_package("ext/" + p, "%s/ext/%s" % (to, p))
    copy_package("compiler/runtime", to + "/runtime")
    for arch in ("x64", "arm64"):
        shutil.copytree("vendor/musl/" + arch, "%s/vendor/musl/%s" % (to, arch),
                        copy_function=shutil.copyfile)
    for f in ("COPYRIGHT", "PIN"):
        shutil.copyfile("vendor/musl/" + f, "%s/vendor/musl/%s" % (to, f))
    os.makedirs(to + "/vendor/windows", exist_ok=True)
    shutil.copyfile("vendor/windows/names.txt", to + "/vendor/windows/names.txt")
    # the second is for the pages of the packages
    for f in ("LICENSE", "LICENSE-docs"):
        if os.path.isfile(f):
            shutil.copyfile(f, to + "/" + f)


def notices(repository):
    # the notices, with where the code stands: in the
    # repository, or in an archive
    here = "repository" if repository else "archive"
    # whose, where, and the text
    parts = [("musl", "vendor/musl/" if repository else
              "vendor/musl/, and bin/sndl for Linux with musl",
              "vendor/musl/COPYRIGHT"),
             ("compiler-rt, of LLVM",
              "vendor/compiler-rt/src/, and vendor/musl/arm64/libc.a"
              if repository else "vendor/musl/arm64/libc.a",
              "vendor/compiler-rt/LICENSE.TXT")]
    for src, at in [("compiler/runtime",
                       "compiler/runtime/" if repository else "runtime/")] + [
            ("std/" + p, "std/%s/" % p) for p in packages] + [
            ("ext/" + p, "ext/%s/" % p) for p in extras]:
        if os.path.isfile(src + "/NOTICE"):
            parts.append((at.rstrip("/"), at, src + "/NOTICE"))
    line = "=" * 60
    out = ("Notices for Sendurel\n\nThis %s holds code of others. "
           "Their notices are below.\n" % here)
    for name, where, path in parts:
        out += "\n%s\n%s\nIn: %s\n%s\n\n%s" % (line, name, where, line, text(path))
    return out


def write(path, out):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(out)


NAME = "THIRD-PARTY-NOTICES"
if sys.argv[1] != "--notices":
    stage(sys.argv[1])
    write(sys.argv[1] + "/" + NAME, notices(False))
elif sys.argv[2:] != ["--check"]:
    write(NAME, notices(True))
elif not os.path.isfile(NAME) or text(NAME) != notices(True):
    sys.exit("stage: %s is not up to date: run "
             "dist/release/stage.py --notices" % NAME)
