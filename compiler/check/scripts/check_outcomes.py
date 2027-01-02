# compiler/check/scripts/check_outcomes.py
# The work of check-outcomes.sh. Its corpus, units(),
# is also that of check_core.py and check_lower.py.
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

SNDL = os.environ.get("SNDL", "out/p9/sndl")
JOBS = int(os.environ.get("JOBS", "0")) or os.cpu_count() or 2
KEPT = "compiler/check/tests/outcomes/messages.txt"
HEAD = ("# Written by compiler/check/scripts/check-outcomes.sh"
        " --accept.\n")
CASES = "compiler/check/tests/cases.d"
KINDS = ("decls", "bodies", "exits", "unique")
EXACT = re.compile(r"// expect: \[(\w+)\] (.*)$")
LOOSE = re.compile(r"^// expect: (.*)$")
# a line of a program that must not compile that has
# a mistake of its own
MARK = re.compile(r"// error\b")
# the messages kept are those for one system, as a
# file may be built for some systems alone
SYSTEM = "linux-x64-musl"
# a program that only a build refuses may have other
# code for the machine of this run: its `// expect:`
# lines are then checked there too
ELSEWHERE = (platform.system(), platform.machine()) != ("Linux", "x86_64")
MESSAGE = re.compile(r"^(.+?):(\d+):\d+: (?:warning: |note: )?(.*?)"
                     r"(?: \[([\w-]+)\])?$")


def slashed(p):
    # a path is named with `/` on Windows too
    return os.path.normpath(p).replace(os.sep, "/")


def sndl_in(d):
    if not os.path.isdir(d):
        return []
    return [os.path.join(d, f) for f in sorted(os.listdir(d))
            if f.endswith(".sndl")]


def programs_in(d):
    # the files and the folders of a folder of cases
    return [os.path.join(d, n) for n in sorted(os.listdir(d))
            if n.endswith(".sndl") or os.path.isdir(os.path.join(d, n))]


def is_test_package(d):
    with open(d + "/package.toml", encoding="utf-8") as f:
        return re.search(r'^kind\s*=\s*"test"', f.read(), re.M) is not None


def units():
    # (unit, group), the corpus
    out = []
    for p in sorted(os.listdir("std")):
        d = os.path.join("std", p)
        if p.startswith(".") or not os.path.isdir(d + "/src"):
            continue
        out.append((d, "std"))
        out += [(f, "std-tests") for f in sndl_in(d + "/tests")]
    for k in KINDS:
        out += [(u, "cases") for u in programs_in(os.path.join(CASES, k))]
    out += [(u, "reject") for u in programs_in("tests/reject/data")]
    out += [(u, "reject") for u in programs_in("compiler/check/tests/reject.d")]
    for top, dirs, files in os.walk("tests"):
        dirs.sort()
        if top == "tests" and "reject" in dirs:
            dirs.remove("reject")
        # the files of a package of the suite are
        # checked one by one, as programs of their own
        if "package.toml" in files and not (
                is_test_package(top) and "src" not in dirs):
            out.append((top, "tests"))
            dirs[:] = []
            continue
        out += [(os.path.join(top, f), "tests") for f in sorted(files)
                if f.endswith(".sndl")]
    for lib in sorted(os.listdir("compiler")) + ["../cli"]:
        d = os.path.normpath(os.path.join("compiler", lib))
        if not os.path.isfile(d + "/package.toml"):
            continue
        g = "cli" if d == "cli" else "compiler"
        out.append((d, g))
        out += [(f, g) for s in ("tests", "tools")
                for f in sndl_in(os.path.join(d, s))]
    return [(slashed(u), g) for u, g in out]


def is_built(unit):
    # a program that says that the build finds its
    # mistake, at compile time
    if not unit.endswith(".sndl"):
        return False
    with open(unit, encoding="utf-8") as f:
        return "\n// build: fails\n" in f.read()


def run(unit, here=False):
    # the exit code and the messages, less the totals,
    # for SYSTEM or for the machine of this run
    target, tmp = [] if here else ["--target", SYSTEM], None
    cmd = [SNDL, "check"] + target + [unit]
    if is_built(unit):
        tmp = tempfile.mkdtemp()
        cmd = [SNDL, "build"] + target + ["-o", tmp + "/program", unit]
    try:
        r = subprocess.run(cmd, capture_output=True, timeout=600)
    except subprocess.TimeoutExpired:
        return 124, ["timed out"]
    finally:
        if tmp:
            shutil.rmtree(tmp)
    # the messages are on stdout, the totals on stderr,
    # and so is what went wrong with the tool itself
    lines = (r.stdout + r.stderr).decode("utf-8", "replace").splitlines()
    return r.returncode, [l for l in lines
                          if l and not l.startswith("check: ")]


def lines_of(unit):
    files = [unit]
    if os.path.isdir(unit):
        files = [os.path.join(d, f) for d, _, fs in os.walk(unit)
                 for f in sorted(fs) if f.endswith(".sndl")]
    for f in files:
        with open(f, encoding="utf-8") as h:
            for i, l in enumerate(h, 1):
                yield slashed(f), i, l.rstrip("\n")


def exact_problems(unit, code, messages):
    left = []
    for l in messages:
        if l.startswith("  "):
            continue  # how an exit or an effect got there
        m = MESSAGE.match(l)
        left.append((slashed(m.group(1)), int(m.group(2)),
                     m.group(4) or "-", m.group(3)) if m
                    else ("-", 0, "-", l))
    out = []
    errors = 0
    for f, i, l in lines_of(unit):
        m = EXACT.search(l)
        if not m:
            continue
        rule, text = m.group(1), m.group(2).strip()
        at = i + 1 if l.strip().startswith("//") else i
        errors += not rule.startswith("W")
        # the cases of decls list what they expect at
        # their top
        hit = next((x for x in left
                    if x[2] == rule and text in x[3]
                    and ("/decls/" in unit or x[:2] == (f, at))), None)
        if hit:
            left.remove(hit)
        else:
            out.append("expected at %s:%d [%s] %s" % (f, at, rule, text))
    out += ["unexpected at %s:%d [%s] %s" % x for x in left]
    if code != (1 if errors else 0):
        out.append("exit %d" % code)
    return out


def marked(unit):
    # the lines marked `// error`; a mark in a comment
    # of its own is about the next line of code
    pending = None
    for f, i, l in lines_of(unit):
        alone = l.strip().startswith("//")
        if pending and not alone:
            yield (f, i)
            pending = None
        if MARK.search(l):
            if l.strip().startswith("// error"):
                pending = f
            else:
                yield (f, i)


def loose_problems(unit, code, messages):
    wanted = [m.group(1).strip() for _, _, l in lines_of(unit)
              for m in [LOOSE.match(l)] if m]
    out = ["expected: " + w for w in wanted
           if not any(w in l for l in messages)]
    if not wanted:
        out.append("no `// expect:` line")
    # one message would meet the line `// expect:`
    # though the other mistakes are accepted
    said = {(slashed(m.group(1)), int(m.group(2)))
            for m in map(MESSAGE.match, messages) if m}
    out += ["no message at %s:%d, marked `// error`" % at
            for at in marked(unit) if at not in said]
    if code != 1:
        out.append("exit %d, not 1" % code)
    return out


def read_kept():
    out = {}
    if not os.path.isfile(KEPT):
        return out
    cur = None
    with open(KEPT, encoding="utf-8") as f:
        for l in f:
            l = l.rstrip("\n")
            if l.startswith("== "):
                cur = l[3:]
                out[cur] = []
            elif cur is not None and l:
                out[cur].append(l)
    return out


def main(args):
    groups, accept, show, part = [], False, 5, None
    i = 0
    while i < len(args):
        if args[i] == "--group":
            i += 1
            groups.append(args[i])
        elif args[i] == "--show":
            i += 1
            show = int(args[i])
        elif args[i] == "--part":
            i += 1
            k, _, n = args[i].partition("/")
            part = (int(k), int(n))
        elif args[i] == "--accept":
            accept = True
        else:
            print("check-outcomes: no option %s" % args[i])
            return 2
        i += 1
    todo = [u for u in units() if not groups or u[1] in groups]
    if part:
        todo = todo[part[0] - 1::part[1]]
    if not todo or not os.path.isfile(SNDL):
        print("check-outcomes: no unit, or no %s" % SNDL)
        return 2
    kept = read_kept()
    with ThreadPoolExecutor(JOBS) as ex:
        ran = list(ex.map(lambda u: run(u[0]), todo))
    totals = {}
    bad = 0
    for (unit, group), (code, messages) in zip(todo, ran):
        t = totals.setdefault(group, [0, 0, 0, 0])
        t[0] += 1
        problems = []
        if code not in (0, 1):
            problems = ["crashed, exit %d" % code] + messages[-show:]
        elif group == "cases":
            problems = exact_problems(unit, code, messages)
        elif group == "reject":
            problems = loose_problems(unit, code, messages)
            if ELSEWHERE and not problems and is_built(unit):
                problems = ["on this machine: " + p for p in
                            loose_problems(unit, *run(unit, here=True))]
        if problems:
            t[2] += 1
            print("NOT MET %s" % unit)
            for p in problems[:show]:
                print("  " + p)
        old = kept.get(unit, [])
        if old != messages:
            t[1] += 1
            print("DIFFERS %s" % unit)
            for l in [x for x in old if x not in messages][:show]:
                print("  no more: " + l)
            for l in [x for x in messages if x not in old][:show]:
                print("  now:     " + l)
        t[3] += bool(messages)
        bad += bool(problems) or (old != messages and not accept)
        kept[unit] = messages
    if not groups and not part:
        there = {u for u, _ in todo}
        for u in [u for u in kept if u not in there]:
            print("GONE %s" % u)
            del kept[u]
            bad += not accept
    for g, t in totals.items():
        print("  %-10s %4d units, %3d with messages, %3d differ from the "
              "kept, %3d with an expectation not met"
              % (g, t[0], t[3], t[1], t[2]))
    if accept:
        os.makedirs(os.path.dirname(KEPT), exist_ok=True)
        with open(KEPT, "w", encoding="utf-8") as f:
            f.write(HEAD)
            for u in sorted(kept):
                if kept[u]:
                    f.write("== %s\n%s\n" % (u, "\n".join(kept[u])))
        print("written: %s" % KEPT)
    print("check-outcomes: %s" % ("as kept" if not bad
                                  else "%d units are not right" % bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
