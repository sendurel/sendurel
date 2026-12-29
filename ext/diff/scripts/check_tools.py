#!/usr/bin/env python3
# ext/diff/scripts/check_tools.py <driver> [cases]
# Tries the patches of ext/diff against `patch` and
# `git apply`, and theirs against it. <driver> is
# tools/main.sndl, built:
#   sndl build -o out/diff ext/diff/tools/main.sndl
# Needs git, patch and diff. Exits with 1 on any
# difference.
import os
import random
import shutil
import subprocess
import sys
import tempfile

DRIVER = os.path.abspath(sys.argv[1])
CASES = int(sys.argv[2]) if len(sys.argv) > 2 else 400
ENV = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull,
           GIT_CONFIG_SYSTEM=os.devnull)
WORDS = [b"a", b"b", b"c", b"}", b"", b"  x = 1", b"-", b"+",
         b"--- a/f", b"+++ b/f", b"@@ -1 +1 @@", b"\\", b" ",
         "d é".encode(), b"diff --git a/f b/f"]
failures = []


def run(cmd, cwd, ok=(0,)):
    p = subprocess.run(cmd, cwd=cwd, env=ENV, capture_output=True)
    if p.returncode not in ok:
        raise RuntimeError("%s: %d\n%s%s" % (
            " ".join(cmd), p.returncode,
            p.stdout.decode(errors="replace"),
            p.stderr.decode(errors="replace")))
    return p.stdout


def put(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)


def get(path):
    if not os.path.exists(path):
        return None
    with open(path, "rb") as f:
        return f.read()


def text(r, crlf):
    end = b"\r\n" if crlf else b"\n"
    words = WORDS[:r.choice([3, 5, len(WORDS)])]
    lines = [r.choice(words) + end for _ in range(r.randrange(0, 40))]
    out = b"".join(lines)
    if out and r.random() < 0.2:
        out = out[:-len(end)]
    return out


def changed(r, a, crlf):
    lines = a.splitlines(keepends=True)
    for _ in range(r.randrange(1, 5)):
        at = r.randrange(0, len(lines) + 1)
        new = text(r, crlf).splitlines(keepends=True)[:r.randrange(0, 4)]
        lines[at:at + r.randrange(0, 4)] = new
    end = b"\r\n" if crlf else b"\n"
    for i in range(len(lines) - 1):
        if not lines[i].endswith(b"\n"):
            lines[i] += end
    return b"".join(lines)


def check(what, got, want, case):
    if got != want:
        failures.append("%s, case %s: %r is not %r" % (what, case, got, want))


def attempt(what, case, work):
    try:
        work()
    except RuntimeError as e:
        failures.append("%s, case %s: %s" % (what, case, e))


def pairs(top, context, seed):
    r = random.Random(seed)
    cases = []
    for i in range(CASES):
        crlf = i % 11 == 10
        a = text(r, crlf)
        b = changed(r, a, crlf) if i % 4 else text(r, crlf)
        cases.append((a, b))
        put("%s/%d/a/f" % (top, i), a)
        put("%s/%d/b/f" % (top, i), b)
    run([DRIVER, "make", top, str(CASES), str(context)], top)
    return cases


def ours(top, context):
    # our patches, applied by git and by patch
    zero = ["--unidiff-zero"] if context == 0 else []
    for i, (a, b) in enumerate(pairs(top, context, context)):
        patch = "%s/%d.patch" % (top, i)
        if a == b:
            continue
        for tool, args in [
                ("git apply", ["git", "apply", "--whitespace=nowarn"] + zero),
                ("patch", ["patch", "-s", "-p1", "--binary",
                           "--no-backup-if-mismatch", "-i"])]:
            work = "%s/%d/%s" % (top, i, tool[:3])
            for old, new, back in [(a, b, False), (b, a, True)]:
                put(work + "/f", old)
                extra = []
                if back:
                    extra = ["-R"]
                cmd = args[:2] + extra + args[2:] + [patch]

                def one():
                    run(cmd, work)
                    check(tool + (" -R" if back else ""),
                          get(work + "/f"), new, "%d -U%d" % (i, context))
                attempt(tool, "%d -U%d" % (i, context), one)


def theirs(top, context):
    # patches of `diff -u` and `git diff`, applied by us
    cases = pairs(top, context, 100 + context)
    repo = top + "/repo"
    os.makedirs(repo)
    run(["git", "init", "-q"], repo)
    for i, (a, b) in enumerate(cases):
        put("%s/f%d" % (repo, i), a)
        patch = "%s/%d.diff" % (top, i)
        put(patch, run(["diff", "-U%d" % context, "--label", "a/f",
                        "--label", "b/f", "a/f", "b/f"],
                       "%s/%d" % (top, i), ok=(0, 1)))
        put("%s/%d/out/f" % (top, i), a)

        def one():
            run([DRIVER, "apply", patch, "%s/%d/a" % (top, i),
                 "%s/%d/out" % (top, i)], top)
            check("diff -u", get("%s/%d/out/f" % (top, i)), b,
                  "%d -U%d" % (i, context))
        attempt("diff -u", "%d -U%d" % (i, context), one)
    run(["git", "add", "-A"], repo)
    shutil.copytree(repo, top + "/old", ignore=shutil.ignore_patterns(".git"))
    for i, (a, b) in enumerate(cases):
        put("%s/f%d" % (repo, i), b)
    put(top + "/git.diff", run(
        ["git", "diff", "--no-renames", "-U%d" % context], repo))
    shutil.copytree(top + "/old", top + "/new")

    def all_of_git():
        run([DRIVER, "apply", top + "/git.diff", top + "/old",
             top + "/new"], top)
        for i, (a, b) in enumerate(cases):
            check("git diff", get("%s/new/f%d" % (top, i)), b,
                  "%d -U%d" % (i, context))
    attempt("git diff", "-U%d" % context, all_of_git)


OLD = {
    "keep": b"1\n2\n3\n4\n5\n6\n7\n8\n",
    "gone": b"bye\n",
    "gone-empty": b"",
    "sub/with space": b"one\ntwo\n",
    "n\u00e9v": b"x\n",
    "moved": b"alpha\nbeta\ngamma\ndelta\nepsilon\n",
}
NEW = {
    "keep": b"1\n2\nthree\n4\n5\n6\n7\n8",
    "added": b"hello\n",
    "added-empty": b"",
    "sub/with space": b"one\n2\n",
    "n\u00e9v": b"y\n",
    "moved to": b"alpha\nbeta\ngamma\nDELTA\nepsilon\n",
}


def trees(top):
    for side, files in [("old", OLD), ("new", NEW)]:
        for name, data in files.items():
            put("%s/%s/%s" % (top, side, name), data)
    names = sorted(set(OLD) | set(NEW))
    run([DRIVER, "tree", top + "/ours.patch", top + "/old",
         top + "/new"] + names, top)

    def same(what, folder):
        for name in names:
            check(what, get("%s/%s" % (folder, name)), NEW.get(name), name)

    for tool, cmd in [
            ("git apply", ["git", "apply"]),
            ("patch", ["patch", "-s", "-p1", "--no-backup-if-mismatch",
                       "-i"])]:
        work = "%s/%s" % (top, tool[:3])
        shutil.copytree(top + "/old", work)

        def one():
            run(cmd + [top + "/ours.patch"], work)
            same("tree, " + tool, work)
        attempt("tree", tool, one)
    repo = top + "/repo"
    shutil.copytree(top + "/old", repo)
    run(["git", "init", "-q"], repo)
    run(["git", "add", "-A"], repo)
    index = run(["git", "write-tree"], repo).strip().decode()
    for name in OLD:
        os.remove("%s/%s" % (repo, name))
    for name, data in NEW.items():
        put("%s/%s" % (repo, name), data)
    os.chmod(repo + "/keep", 0o755)
    run(["git", "add", "-A"], repo)
    put(top + "/git.patch", run(
        ["git", "diff", "--cached", "-M", index], repo))
    shutil.copytree(top + "/old", top + "/back")

    def by_us():
        run([DRIVER, "apply", top + "/git.patch", top + "/old",
             top + "/back"], top)
        # a mode is not the business of `apply`
        same("tree, git diff -M", top + "/back")
    attempt("tree", "git diff -M", by_us)


with tempfile.TemporaryDirectory() as tmp:
    for context in (0, 1, 3):
        ours("%s/ours%d" % (tmp, context), context)
        theirs("%s/theirs%d" % (tmp, context), context)
    trees(tmp + "/tree")
for line in failures[:20]:
    print(line)
print("check_tools: %d pairs for each of -U0, -U1, -U3, %d differences"
      % (CASES, len(failures)))
sys.exit(1 if failures else 0)
