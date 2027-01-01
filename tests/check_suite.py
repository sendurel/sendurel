# tests/check_suite.py
# The work of check-suite.sh: runs each target,
# reads the outcome of each block, and compares with
# the kept outcomes. The kept file has a line for
# each file with test blocks, with their number, and
# under it a line for each block that does not pass.
# A target with no block has the line `none`.
import glob
import os
import re
import signal
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

SNDL = os.environ.get("SNDL", "out/p9/sndl")
EVAL = os.environ.get("EVAL", "out/p3/eval")
JOBS = int(os.environ.get("JOBS", "0")) or os.cpu_count() or 2
LIMIT = int(os.environ.get("LIMIT", "600"))
LOG = os.environ.get("LOG", "")
KEPT = "tests/outcomes"
HEAD = "# Written by tests/check-suite.sh --accept.\n"
# the first lines of a file that some systems leave out
WHEN = re.compile(r"^@file:when\(build\.target\.os (==|!=) (\w+)\)", re.M)
SYSTEMS = {"linux": "Linux", "darwin": "MacOs", "macos": "MacOs",
           "win32": "Windows", "windows": "Windows"}
LINE = re.compile(r"^(pass|fail|not built|skip|xfail)\s+(.*)$")


def tested(package):
    # whether a package has files right under tests/
    t = package + "/tests"
    return os.path.isfile(package + "/package.toml") and \
        os.path.isdir(t) and any(f.endswith(".sndl") for f in os.listdir(t))


def is_kind(d, kind):
    m = d + "/package.toml"
    if not os.path.isfile(m):
        return False
    with open(m, encoding="utf-8") as f:
        return re.search(r'^kind\s*=\s*"%s"' % kind, f.read(),
                         re.M) is not None


def is_test_package(d):
    return is_kind(d, "test")


def natives(d, seen):
    # the native packages of the toolchain that a
    # package links: those its manifest names, and
    # those of the packages of std/ that its source
    # imports
    if d in seen or not os.path.isfile(d + "/package.toml"):
        return set()
    seen.add(d)
    with open(d + "/package.toml", encoding="utf-8") as f:
        out = {n for n in re.findall(r'^"(ext/[a-z0-9-]+)"\s*=',
                                     f.read(), re.M)
               if is_kind(n, "native")}
    for root, dirs, files in os.walk(d):
        dirs[:] = [x for x in dirs
                   if x not in ("out", "native", "source", "data")]
        for name in files:
            if name.endswith(".sndl"):
                with open(os.path.join(root, name), encoding="utf-8") as f:
                    for p in re.findall(r"^import (std/[a-z0-9-]+)",
                                        f.read(), re.M):
                        out |= natives(p, seen)
    return out


def lacks_library(d, use_eval):
    # a package over a native package of the toolchain
    # calls its library: it runs as native code, and
    # where the library is built, which the package's
    # scripts/build.sh does. A package that reaches
    # one through a package of std/ needs it built
    # too, and runs on the interpreter
    with open(d + "/package.toml", encoding="utf-8") as f:
        own = [n for n in re.findall(r'^"(ext/[a-z0-9-]+)"\s*=',
                                     f.read(), re.M)
               if is_kind(n, "native")]
    if use_eval:
        return bool(own)
    return any(not glob.glob(n + "/native/*/*")
               for n in natives(d, set()))


def targets(use_eval):
    # (group, target): each package of std/ and of
    # ext/, and each package under tests/ whole, other files one by
    # one; and the packages of the compiler and the tool,
    # which the interpreter leaves out, with tests/reject,
    # which runs the checker: one of them takes it over
    # ten minutes
    out = []
    for p in sorted(os.listdir("std")):
        d = "std/" + p
        if not p.startswith(".") and os.path.isdir(d) \
                and not lacks_library(d, use_eval):
            out.append((d, d))
    for p in sorted(os.listdir("ext")) if os.path.isdir("ext") else []:
        d = "ext/" + p
        # a native package may have nothing to test
        if os.path.isfile(d + "/package.toml") \
                and (tested(d) or not is_kind(d, "native")) \
                and not lacks_library(d, use_eval):
            out.append((d, d))
    for top, dirs, files in os.walk("tests"):
        dirs.sort()
        # a target is named with `/` on Windows too
        top = top.replace(os.sep, "/")
        if top == "tests":
            # tests/foreign needs a C library of the
            # machine: check-foreign-sample.sh runs it
            dirs[:] = [d for d in dirs
                       if d not in ("outcomes", "foreign")
                       and (d != "reject" or not use_eval and
                            is_test_package("tests/reject"))]
        if "package.toml" in files:
            out.append((os.path.dirname(top), top))
            # a test package runs whole; its `data/` may
            # hold packages and files of their own, but
            # for the programs that must not compile
            dirs[:] = ["data"] if is_test_package(top) \
                and top != "tests/reject" and "data" in dirs else []
            continue
        for f in sorted(files):
            if f.endswith(".sndl"):
                out.append((top, top + "/" + f))
    own = ["cli"] + ["compiler/" + d for d in os.listdir("compiler")]
    for d in [] if use_eval else own:
        # compiler/speed counts instructions: it has a
        # check of its own
        if d != "compiler/speed" and tested(d):
            out.append((d, d))
    return sorted(out, key=lambda t: t[1])


def picked(only, group, target):
    return not only or any(
        x == o or x.startswith(o + "/")
        for o in only for x in (group, target))


def run(target, use_eval, system):
    # what the target printed, its exit code, and how it
    # was stopped:
    # "", "timed out", "crashed", or "no outcome" when
    # it failed and named no block. It runs in a process
    # group of its own, so a limit stops its runner too.
    # Its text goes to the folder LOG at once.
    text, code, how = run_plain(target, use_eval, system)
    if LOG:
        os.makedirs(LOG, exist_ok=True)
        with open(os.path.join(LOG, target.replace("/", "_") + ".txt"),
                  "w", encoding="utf-8") as f:
            f.write(text + ("\n!! %s\n" % how if how else ""))
    return text, code, how


def run_plain(target, use_eval, system):
    env = dict(os.environ)
    # Windows may still hold a program that has just
    # ended, and then its folder stays
    with tempfile.TemporaryDirectory(
            ignore_cleanup_errors=True) as tmp:
        env["SNDL_OUT"] = tmp
        env["SNDL_RUN_OUT"] = os.path.join(tmp, "run")
        cmd = [EVAL if use_eval else SNDL, "test"]
        if system:
            cmd += ["--target", system]
        p = subprocess.Popen(cmd + [target],
                             stdin=subprocess.DEVNULL,
                             stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, text=True,
                             errors="replace", env=env,
                             start_new_session=True)
        try:
            text, _ = p.communicate(timeout=LIMIT)
        except subprocess.TimeoutExpired:
            # Windows has no groups of processes
            if hasattr(os, "killpg"):
                os.killpg(p.pid, signal.SIGKILL)
            else:
                p.kill()
            text, _ = p.communicate()
            return text or "", p.returncode, "timed out"
    if p.returncode < 0 or p.returncode > 2:
        return text, p.returncode, "crashed"
    if p.returncode and not any(LINE.match(l) for l in text.splitlines()):
        return text, p.returncode, "no outcome"
    return text, p.returncode, ""


def the_end(text, code, old, new):
    # the exit code and the last lines, when blocks are
    # missing: the target may have ended early, and it
    # names none of those that did not run
    def count(lines):
        return sum(int(l.rsplit("\t", 1)[1]) for l in lines.splitlines()
                   if re.search(r"^\S.*\t\d+$", l))
    a, b = count(old), count(new)
    if b >= a:
        return []
    return ["  %d of %d blocks are missing; exit code %s; its last lines:"
            % (a - b, a, code)] + [
                "    " + l[:300] for l in text.rstrip().splitlines()[-20:]]


def outcomes(target, text, how):
    # file -> [(block, outcome, detail)], in the order
    # they ran
    files = {}
    cur = target
    for line in text.splitlines():
        if line.startswith("== "):
            cur = line[3:].strip().replace("\\", "/")
            continue
        m = LINE.match(line)
        if not m:
            continue
        name, detail = m.group(2), ""
        if m.group(1) != "pass":
            name, _, detail = name.partition(": ")
        files.setdefault(cur, []).append((name.strip(), m.group(1), detail))
    if how:
        files.setdefault(target, []).append(("(the run)", how, ""))
    return files


def kept_text(target, files):
    # the lines of a target in the kept file
    if not files:
        return "%s\tnone\n" % target
    out = ""
    for f in sorted(files):
        blocks = files[f]
        out += "%s\t%d\n" % (f, len(blocks))
        for name, o, _ in blocks:
            if o not in ("pass", "skip", "xfail"):
                out += "  %s\t%s\n" % (o, name)
    return out


def left_out(name):
    # the package of a file whose package is no target
    # here, since its library is not built: its lines
    # are kept under the package, as a target's are
    m = re.match(r"(std|ext)/[a-z0-9-]+(?=/)", name)
    if m and os.path.isfile(m.group(0) + "/package.toml"):
        return m.group(0)
    return name


def read_kept(path, all_targets):
    # target -> its lines
    out = {}
    if not os.path.isfile(path):
        return out
    names = [t for _, t in all_targets]
    cur = None
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.startswith("#"):
                continue
            if not line.startswith("  "):
                name = line.split("\t")[0]
                cur = max((t for t in names
                           if name == t
                           or name.startswith((t + "/", t + ","))),
                          key=len, default=left_out(name))
            out[cur] = out.get(cur, "") + line
    return out


def built_there(name, system):
    # whether a file is built for the system, by its
    # `@file:when` on the system's name
    if not os.path.isfile(name):
        return True
    with open(name, encoding="utf-8") as f:
        m = WHEN.search(f.read())
    here = SYSTEMS.get((system or sys.platform).split("-")[0], "")
    return not m or (m.group(1) == "==") == (m.group(2) == here)


def kept_there(target, text, system):
    # the kept lines of a target, less those of the
    # files that are not built for the system
    out, keep = "", True
    for line in text.splitlines(True):
        if not line.startswith("  "):
            keep = built_there(line.split("\t")[0], system)
        out += line if keep else ""
    return out or ("%s\tnone\n" % target if text else "")


def kept_elsewhere(text, system):
    # the kept lines of the files that are not built
    # for the system
    out, keep = "", False
    for line in text.splitlines(True):
        if not line.startswith("  "):
            keep = not built_there(line.split("\t")[0], system)
        out += line if keep else ""
    return out


def joined(a, b):
    # the lines of two sets of files, in the order of
    # the files
    if not a or not b or a.endswith("\tnone\n"):
        return b or a
    parts = []
    for line in (a + b).splitlines(True):
        if line.startswith("  "):
            parts[-1] += line
        else:
            parts.append(line)
    return "".join(sorted(parts, key=lambda p: p.split("\t")[0]))


def unkept(target, text, system):
    # the files with tests that only another system
    # builds and that have no kept line. That system
    # would be the first to see it
    have = {l.split("\t")[0] for l in text.splitlines()
            if not l.startswith("  ")}
    names = [target]
    for d in ("src", "tests"):
        for top, dirs, files in os.walk(target + "/" + d):
            # programs that a test reads
            dirs[:] = [x for x in dirs if not x.endswith(".d")]
            names += [top.replace(os.sep, "/") + "/" + f for f in files]
    out = []
    for n in sorted(names):
        if n.endswith(".sndl") and n not in have \
                and not built_there(n, system):
            with open(n, encoding="utf-8") as f:
                if re.search(r'^test "', f.read(), re.M):
                    out.append(n)
    return out


def differences(old, new, files):
    # what differs between the kept lines of a target
    # and its new ones, with the detail of a failure
    details = {(n, o): d for bs in files.values() for n, o, d in bs}
    a, b = old.splitlines(), new.splitlines()
    out = ["  no more: " + l.strip().replace("\t", ": ")
           for l in a if l not in b]
    for l in b:
        if l in a:
            continue
        o, _, n = l.strip().partition("\t")
        d = details.get((n, o), "")
        out.append("  now:     " + l.strip().replace("\t", ": ")
                   + (": " + d[:200] if d else ""))
    return out


def main(args):
    part, only, flags, system = None, [], set(), ""
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--part":
            i += 1
            k, _, n = args[i].partition("/")
            part = (int(k), int(n))
        elif a == "--target":
            i += 1
            system = args[i]
        elif a in ("--eval", "--accept", "--list"):
            flags.add(a)
        elif a.startswith("--"):
            print("check-suite: no option %s" % a)
            return 2
        else:
            only.append(a.rstrip("/"))
        i += 1
    use_eval = "--eval" in flags
    everything = targets(use_eval)
    todo = [t for g, t in everything if picked(only, g, t)]
    if part:
        todo = todo[part[0] - 1::part[1]]
    if "--list" in flags:
        print("\n".join(todo))
        return 0
    if not todo:
        print("check-suite: no target of that name")
        return 2
    tool = EVAL if use_eval else SNDL
    if not os.path.isfile(tool):
        print("check-suite: there is no %s" % tool)
        return 2
    path = "%s/%s.txt" % (KEPT, "interpreter" if use_eval else "native")
    kept = read_kept(path, everything)
    # what a system gives that the others do not
    own = "%s/native.%s.txt" % (KEPT, system)
    if system:
        kept.update(read_kept(own, everything))
    with ThreadPoolExecutor(JOBS) as ex:
        ran = list(ex.map(lambda t: run(t, use_eval, system), todo))
    blocks = passed = differ = 0
    new = {}
    for t, (text, code, how) in zip(todo, ran):
        files = outcomes(t, text, how)
        new[t] = kept_text(t, files)
        for bs in files.values():
            blocks += len(bs)
            passed += sum(1 for b in bs if b[1] in ("pass", "skip", "xfail"))
        old = kept_there(t, kept.get(t, ""), system)
        if new[t] != old:
            differ += 1
            print("DIFFERS %s" % t)
            for l in differences(old, new[t], files):
                print(l)
            for l in the_end(text, code, old, new[t]):
                print(l)
            if not files:
                for l in text.strip().splitlines()[:3]:
                    print("    " + l[:200])
        missing = unkept(t, kept.get(t, ""), system)
        if missing:
            if new[t] == old:
                differ += 1
                print("DIFFERS %s" % t)
            for n in missing:
                print("  no line: %s, which another system builds: "
                      "write its number of blocks" % n)
    gone = []
    if not only and not part:
        gone = [t for t in kept if t not in new
                and not (os.path.isfile(t + "/package.toml")
                         and lacks_library(t, use_eval))]
        for t in gone:
            print("GONE %s" % t)
    print("check-suite%s: %d targets, %d blocks, %d pass, %d do not; "
          "%d targets differ from %s, %d are gone"
          % (" --eval" if use_eval else "", len(todo), blocks, passed,
             blocks - passed, differ, path, len(gone)))
    if "--accept" in flags and system:
        # only what differs from the common outcomes
        mine = read_kept(own, everything)
        common = read_kept(path, everything)
        mine.update(new)
        with open(own, "w", encoding="utf-8") as f:
            f.write(HEAD + "".join(mine[t] for t in sorted(mine)
                                   if mine[t] != common.get(t)))
        print("written: %s" % own)
        return 0
    if "--accept" in flags:
        for t in new:
            kept[t] = joined(new[t], kept_elsewhere(kept.get(t, ""), system))
        for t in gone:
            del kept[t]
        os.makedirs(KEPT, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(HEAD + "".join(kept[t] for t in sorted(kept)))
        print("written: %s" % path)
        return 0
    return 1 if differ or gone else 0


sys.exit(main(sys.argv[1:]))
