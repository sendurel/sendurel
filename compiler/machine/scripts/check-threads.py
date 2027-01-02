#!/usr/bin/env python3
# compiler/machine/scripts/check-threads.py
#     [--runs N] [--jobs N] [--limit SECONDS]
#     [--slow SECONDS]
#     [--no-races] [--only-races] [--keep DIR]
#     [case..]
# Runs each program that uses threads some
# hundreds of times on a loaded machine, and once
# under a race checker. Run from the root, with
# the machine tool built (out/p6/machine, or
# MACHINE=path).
#
# A case is a name in compiler/machine/tests/
# native.d/, of a file or of a package
# (`<name>.pkg`), or the path of either. A file
# with `fn main` is a program, any other a file of
# test blocks. Without cases: each of native.d
# that begins with `threads` or names
# `threadPool`, and each test file under
# std/*/tests and tests/ that names it.
#
# The runs (300 of each case, four at once for
# each processor): on Linux they take turns between
# the program with musl, with glibc, and with musl
# and an object for each module, as the `sndl`
# tool builds it (SNDL_SPLIT=1). A case with
# `// env: SNDL_LIBC=glibc` is built with glibc
# alone: it looks up functions as it runs, and a
# static program of musl has none to find. What
# differs from one run to the next is drawn from
# its number: freed memory is filled in most
# (SNDL_POISON=1), some are held to one or two
# processors, some give way to all others. Each
# counts its live objects (SNDL_LIVE=1). A run
# fails when it
# - does not end within the limit (60 s): its
#   state and its stacks are printed;
# - is ended by a signal;
# - ends with another exit code, standard output or
#   standard error than the case says, in the
#   words of check-native.sh (`.out`, `.err`,
#   `// exit: N`, `// args:`, `// env:`,
#   `// live: N`), which a package has in its
#   `expected.out` and the file with its `main`,
#   with `// err: any` for standard error that is
#   not compared; a file of test blocks must
#   exit with 0 and print the same each time;
# - ends with other live objects;
# - is right and takes longer than --slow, when that
#   is given: a wake or a cancel that is lost shows
#   as a run that waits for some later timer. The
#   middle and the longest time of the runs are
#   printed in any case.
# For the first of each kind of failure the output
# and the command that repeats it are printed. The
# programs of a case that failed are kept.
#
# The race check (Linux x64, valgrind and gcc):
# helgrind knows the locks of pthread and not
# ours, so it would report what our locks guard,
# and it looks away from the memory our allocator
# makes ready. The case is built with glibc over a
# copy of the runtime in which every
# `sndl_atomic_*` says what comes before what, and
# race-marks.c is loaded with it. What helgrind
# prints then are two threads at one word with
# nothing between them that orders them. It sees
# only what the one run does. It takes every
# atomic step for the strongest order, which is
# what they have, and it knows the counts of
# shared objects (`sndl_dec`). A plain write beside
# an atomic step is reported, a plain read of a
# word that others change by atomic steps is not:
# helgrind takes an atomic step for a read. So is
# the count of a shared object left out. A step
# that the machine level writes in a routine of its own
# is not marked: add it to race-marks.c.
#
# A value made once (a module value, a `lazy`) is
# read with no lock: "done" is read with an acquire
# (`LoadAcq`), and the maker wrote it last, with a
# release. On x64 that read is a plain `mov`, which
# helgrind can't tell from any other. So `lockOnce`
# changes the program for the race check: each use
# asks the runtime, whose steps are marked. The
# race check then says nothing of the order of the
# read itself. It is right when `ldar` comes before
# each read of the value in the code for ARM64.
#
# The words of a scheduler that the timer of the
# turns reads with no lock are stored by `rtTell`, a
# plain store. x64 keeps the order of stores, and
# the race check makes an atomic step of it. So it
# does not say that ARM64 is right there.
#
# TARGET=windows-x64 (in WSL) runs the programs on
# Windows, with no choice of processors and no
# stacks of a hang. TARGET=linux-arm64
# RUNNER="qemu-aarch64" runs them emulated, which
# hides mistakes in the order of steps. Exit code
# 1 when a run fails or a race is found.
import glob, os, random, re, shutil, signal, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor
from importlib.util import module_from_spec, spec_from_file_location

HERE = os.path.dirname(os.path.abspath(__file__))
CASES = "compiler/machine/tests/native.d/"
spec = spec_from_file_location("hangs", HERE + "/check-hangs.py")
hangs = module_from_spec(spec)
spec.loader.exec_module(hangs)

M = os.environ.get("MACHINE", "out/p6/machine")
TARGET = os.environ.get("TARGET", "")
RUNNER = os.environ.get("RUNNER", "").split()
WINDOWS = TARGET.startswith("windows")
# macOS has no list of the processors a program
# may use, and no taskset
if hasattr(os, "sched_getaffinity"): CPUS = sorted(os.sched_getaffinity(0))
else: CPUS = list(range(os.cpu_count() or 1))
TASKSET = shutil.which("taskset") is not None


def sh(cmd, env=None, **k):
    return subprocess.run(cmd, env={**os.environ, **(env or {})},
        stdin=subprocess.DEVNULL, capture_output=True, text=True,
        errors="replace", **k)


class Case:
    slow = 0.0

    def __init__(self, path):
        self.path = path
        self.name = os.path.basename(path).rsplit(".", 1)[0]
        pkg = path.endswith(".pkg")
        main = path
        if pkg:
            main = next((f for f in sorted(glob.glob(path + "/src/**/*.sndl",
                recursive=True)) if re.search(r"^(pub )?fn main\b", open(f).read(), re.M)), "")
            if not main: sys.exit(path + ": no file with a main")
        text = open(main).read()
        self.main = re.search(r"^(pub )?fn main\b", text, re.M) is not None
        word = lambda k: (re.findall(r"^// %s: (.*)$" % k, text, re.M) or [""])[0]
        self.code = int(word("exit") or 0)
        self.args = word("args").split()
        self.env = dict(p.split("=", 1) for p in word("env").split() if "=" in p)
        self.live = int(word("live") or 0)
        base = path + "/expected" if pkg else path[:-5]
        beside = lambda x: open(base + x).read() if os.path.exists(base + x) else ""
        self.out = beside(".out") if self.main else None
        self.err = beside(".err") if self.main and word("err") != "any" else None

    # builds the case; the words of a failure or ""
    def build(self, to, libc, env=None):
        env = dict(env or {})
        if libc == "glibc": env["SNDL_LIBC"] = "glibc"
        if libc == "split": env["SNDL_SPLIT"] = "1"
        t = ["--target", TARGET] if TARGET else []
        if self.main: cmd = [M, "build"] + t + ["-o", to, self.path]
        else:
            cmd = [M, "test"] + t + ["--no-run", self.path]
            env["SNDL_RUN_OUT"] = to
        if os.path.exists(to): os.remove(to)
        r = sh(cmd, env)
        if r.returncode == 0 and os.path.exists(to): return ""
        return "%s: does not build (%s): %s" % (self.name, libc or TARGET,
            (r.stderr + r.stdout)[-800:])


def allCases():
    fs = [f for f in sorted(glob.glob(CASES + "*.sndl"))
        if os.path.basename(f).startswith("threads") or "threadPool" in open(f).read()]
    # what only Linux on x64 has
    if TARGET not in ("", "linux-x64", "linux-x64-musl", "linux-x64-glibc"):
        fs = [f for f in fs if "// x64: only\n" not in open(f).read()]
    # what only a program with glibc can do
    if TARGET and not TARGET.endswith("-glibc"):
        fs = [f for f in fs if "// env: SNDL_LIBC=glibc\n" not in open(f).read()]
    fs += [d for d in sorted(glob.glob(CASES + "*.pkg"))
        if os.path.exists(d + "/expected.out")
        and (os.path.basename(d).startswith("threads") or any("threadPool" in open(f).read()
            for f in glob.glob(d + "/src/**/*.sndl", recursive=True)))]
    ts = glob.glob("std/*/tests/**/*.sndl", recursive=True) \
        + glob.glob("tests/**/*.sndl", recursive=True)
    return fs + sorted(f for f in ts if "threadPool" in open(f).read()
        and "/reject/" not in f)


# How run `i` is made: the words before the
# program, and its variables.
def setup(i):
    r = random.Random(i)
    env = {"SNDL_LIVE": "1"}
    if r.random() < 0.75: env["SNDL_POISON"] = "1"
    pre = []
    if not WINDOWS:
        k = r.random()
        n = 1 if k < 0.15 else 2 if k < 0.35 else 0
        if TASKSET and 0 < n < len(CPUS):
            pre += ["taskset", "-c", ",".join(map(str, r.sample(CPUS, n)))]
        if r.random() < 0.2: pre += ["nice", "-n", "19"]
    return pre, env


def shown(env, cmd):
    q = lambda w: w if re.fullmatch(r"[\w./:=,@%+-]+", w) else "'" + w + "'"
    return " ".join([k + "=" + q(v) for k, v in env.items()] + [q(c) for c in cmd])


def split(err):
    seen = re.findall(r"^live objects: (-?\d+)$", err, re.M)
    return re.sub(r"^live objects: .*\n?", "", err, flags=re.M), \
        int(seen[0]) if seen else None


def run(case, prog, i, limit, first):
    pre, env = setup(i)
    env = {**env, **case.env}
    env.pop("SNDL_LIBC", None)
    cmd = pre + RUNNER + [prog] + case.args
    full = {**os.environ, **env}
    if WINDOWS:
        full["WSLENV"] = ":".join([os.environ.get("WSLENV", "")] + [k + "/w" for k in env])
    t = time.time()
    p = subprocess.Popen(cmd, env=full, stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
    note = ""
    try: out, err = p.communicate(timeout=limit)
    except subprocess.TimeoutExpired:
        if not WINDOWS: note = "\n".join(hangs.look(q) for q in hangs.tree(p.pid))
        try: os.killpg(p.pid, signal.SIGKILL)
        except ProcessLookupError: pass
        # a program of Windows may keep the pipes
        # open: it is ended with the others, below
        try: out, err = p.communicate(timeout=5)
        except subprocess.TimeoutExpired: out, err = b"", b""
        return "hang", cmd, env, time.time() - t, note
    dec = lambda b: b.decode(errors="replace").replace("\r\n", "\n")
    out, (err, live) = dec(out), split(dec(err))
    kind = ""
    if p.returncode < 0 or p.returncode in (132, 134, 135, 136, 139):
        kind = "crash"
        n = -p.returncode if p.returncode < 0 else p.returncode - 128
        note = signal.Signals(n).name
    elif p.returncode != case.code: kind, note = "exit code", str(p.returncode)
    elif case.out is not None and out != case.out: kind = "output"
    elif case.err is not None and err != case.err: kind = "error output"
    elif case.out is None and first.setdefault("out", out) != out:
        kind, note = "output", "not that of the first run"
    elif case.code == 0 and live != case.live:
        kind, note = "live objects", "%s, not %d" % (live, case.live)
    elif case.slow and time.time() - t > case.slow:
        kind, note = "slow", "%.1f s" % (time.time() - t)
    if kind:
        note += "\nstdout: %s\nstderr: %s" % (out[-1500:], err[-2500:])
    return kind, cmd, env, time.time() - t, note


def stress(case, runs, jobs, limit, dir):
    progs = []
    both = ["glibc"] if case.env.get("SNDL_LIBC") == "glibc" else ["musl", "glibc", "split"]
    for libc in [""] if TARGET else both:
        to = "%s/%s%s%s" % (dir, case.name, "-" + libc if libc else "",
            "-%d.exe" % os.getpid() if WINDOWS else "")
        bad = case.build(to, libc)
        if bad: return print(bad, flush=True) or 1
        progs.append(to)
    first, t = {}, time.time()
    with ThreadPoolExecutor(jobs) as ex:
        rs = list(ex.map(lambda i: run(case, progs[i % len(progs)], i, limit, first),
            range(runs)))
    if WINDOWS:
        # what a hang left: only programs of this
        # name, which has our process number
        sh(["taskkill.exe", "/F", "/IM", os.path.basename(progs[0])])
    kinds = {}
    for i, r in enumerate(rs):
        if r[0]: kinds.setdefault(r[0], []).append((i, r))
    print("%s: %d runs, %d at once, %.0f s, the middle %.2f s, the longest %.2f s: %s"
        % (case.name, runs, jobs, time.time() - t, sorted(r[3] for r in rs)[runs // 2],
        max(r[3] for r in rs),
        ", ".join("%d %s" % (len(v), k) for k, v in kinds.items()) or "all right"),
        flush=True)
    for k, v in kinds.items():
        i, (_, cmd, env, _, note) = v[0]
        print("  %s, run %d (all: %s)" % (k, i, " ".join(str(x[0]) for x in v[:20])))
        print("  " + note.strip().replace("\n", "\n  "))
        print("  once: " + shown(env, cmd))
        if k == "crash" and not RUNNER and not WINDOWS:
            print("  until it stops, with its stacks: while " + shown(env, cmd[:cmd.index(
                next(p for p in progs if p in cmd))] + ["gdb", "-batch", "-nx", "-ex", "run",
                "-ex", "thread apply all bt", "-return-child-result", "--args"]
                + cmd[len(cmd) - 1 - len(case.args):]) + "; do :; done")
        print("  many times: %s python3 %s/check-hangs.py --runs 1000 --code %d -- %s"
            % (shown(env, []), os.path.relpath(HERE), case.code, shown({}, cmd)), flush=True)
    return 1 if kinds else 0


# ---- the race check

MARKS = """// Written by check-threads.py: the atomic steps,
// each with what it orders (race-marks.c).

fn raceBefore(a: Int) =
  let _ = mprotect(a, 0, 5460225)

fn raceAfter(a: Int) =
  let _ = mprotect(a, 0, 5460226)

fn raceLast(a: Int) =
  let _ = mprotect(a, 0, 5460227)

fn raceFresh(a: Int) =
  let _ = mprotect(a, 0, 5460228)

"""


def marks():
    out = MARKS
    for s in ("", "32"):
        out += """fn race_load%s(a: Int): Int =
  let v = sndl_atomic_load%s(a)
  raceAfter(a)
  v

fn race_store%s(a: Int, v: Int) =
  raceBefore(a)
  sndl_atomic_store%s(a, v)

fn race_cas%s(a: Int, old: Int, new: Int): Int =
  // one that fails gives nothing to the others
  let was = sndl_atomic_load%s(a)
  if was != old then
    raceAfter(a)
    return was
  raceBefore(a)
  let v = sndl_atomic_cas%s(a, old, new)
  raceAfter(a)
  v

""".replace("%s", s)
        for op in ("add", "swap"):
            out += """fn race_%s(a: Int, x: Int): Int =
  raceBefore(a)
  let v = sndl_atomic_%s(a, x)
  raceAfter(a)
  v

""".replace("%s", op + s)
    return out


# The names of the atomic steps that a copy of the
# runtime declares; one that it does not is
# declared here.
def markedRuntime(dir):
    to = dir + "/runtime"
    shutil.copytree(os.environ.get("SNDL_RUNTIME", "compiler/runtime"), to)
    declared = set()
    for f in glob.glob(to + "/src/runtime/*.sndl"):
        s = open(f).read()
        declared |= set(re.findall(r"^\s+fn (sndl_atomic_\w+)\(", s, re.M))
        s = re.sub(r"(?<!fn )\bsndl_atomic_(\w+)\(", r"race_\1(", s)
        head = "pub fn rtFree(p: Int) =\n"
        if head in s: s = s.replace(head, head + "  raceLast(p + 4)\n")
        # the stack of a block goes to the next
        # thread by a step of machine/rt.sndl
        s = s.replace("pub fn rtFarEnd(rec: Int) = rtFarCells(rec)\n",
            "pub fn rtFarEnd(rec: Int) =\n  rtFarCells(rec)\n  raceBefore(baseOf(rec) - 64)\n")
        # what the timer of the turns reads with no
        # lock: a plain store, which x64 keeps in order
        s = s.replace("pub fn rtTell(p: Int, v: Int) = sndl_store(p, v)\n",
            "pub fn rtTell(p: Int, v: Int) = race_store(p, v)\n")
        # the last step of another thread at a scheduler
        # lowers this count: helgrind takes it for a read
        # with no order, when the memory is used again
        head = "fn untilUnused(s: Int) =\n"
        if head in s:
            at = s.index("\n\n", s.index(head))
            s = s[:at] + "\n  raceFresh(s + sUsers())" + s[at:]
        open(f, "w").write(s)
    text = marks()
    for op, more in (("load", ""), ("store", ", v: Int"), ("add", ", d: Int"),
            ("swap", ", v: Int"), ("cas", ", old: Int, new: Int")):
        for s in ("", "32"):
            n = "sndl_atomic_" + op + s
            if n not in declared:
                text += 'extern "C"\n  fn %s(a: Int%s)%s\n\n' % (n, more,
                    "" if op == "store" else ": Int")
    open(to + "/src/runtime/race.sndl", "w").write(text)
    return to


# The jump past the call of rtOnceEnter or
# rtLazyEnter, taken when "done" is read as set:
# `mov rax, [r11]` or `[r11 + 24]`, `test`, `jne`,
# and the start of the call: the value's address into
# rdi, unless it is there already, and rbp into rsi.
# It becomes a `nop`.
def lockOnce(prog):
    b, n = bytearray(open(prog, "rb").read()), 0
    for m in re.finditer(rb"\x49\x8b(?:\x03|\x43\x18)\x48\x85\xc0(\x75.|\x0f\x85....)"
            rb"(?:[\x48\x4c]\x89[\xc7\xcf\xd7\xdf\xe7\xef\xf7\xff])?\x48\x89\xee\xe8",
            bytes(b), re.S):
        k = len(m.group(1))
        b[m.start(1):m.end(1)] = b"\x66\x90" if k == 2 else bytes.fromhex("660f1f440000")
        n += 1
    open(prog, "wb").write(b)
    return n


def races(cases, dir):
    if not shutil.which("valgrind"): return print("no valgrind: no race check") or 1
    lib = os.path.abspath(dir + "/race-marks.so")
    r = sh(["gcc", "-shared", "-fPIC", "-O2", "-o", lib, HERE + "/race-marks.c"])
    if r.returncode: return print("race-marks.c: " + r.stderr) or 1
    rt, bad = markedRuntime(dir), 0
    for case in cases:
        prog, log = "%s/%s-races" % (dir, case.name), "%s/%s-races.log" % (dir, case.name)
        no = case.build(prog, "glibc", {"SNDL_RUNTIME": rt})
        if no:
            print(no, flush=True)
            bad = 1
            continue
        lockOnce(prog)
        env = {**case.env, "LD_PRELOAD": lib}
        env.pop("SNDL_LIBC", None)
        cmd = ["valgrind", "--tool=helgrind", "--history-level=full",
            "--error-limit=no", "--fair-sched=yes", "--num-callers=16", "--log-file=" + log, prog] + case.args
        t = time.time()
        try: r = sh(cmd, env, timeout=1200)
        except subprocess.TimeoutExpired:
            print("%s: not ended after 1200 s under helgrind; %s" % (case.name, log))
            bad = 1
            continue
        text = re.sub(r"^==\d+== ?", "", open(log).read(), flags=re.M)
        found = [b for b in re.split(r"\n-{40,}\n", text)
            if re.search(r"Possible data race|lock order|Thread #\d+:? .*(unlocked|exiting)", b)]
        # the mark of rtFarEnd comes some reads of
        # sndl_co_after before the step that gives the
        # stack, so those are no races. One after
        # that step would not be seen here either
        found = [b for b in found if not re.search(
            r"previous read of size \d+ by [^\n]*\n[^\n]*\n\s+at 0x\w+: sndl_co_after\b", b)]
        right = r.returncode == case.code and (case.out is None or r.stdout == case.out)
        print("%s: helgrind, %.0f s: %d places with a race%s" % (case.name, time.time() - t,
            len(found), "" if right else "; the program ended otherwise than it should, exit %d"
            % r.returncode), flush=True)
        if not right: print("  " + (r.stdout[-600:] + r.stderr[-1200:]).replace("\n", "\n  "))
        if found or not right:
            bad = 1
            for b in found[:12]:
                print("  " + re.sub(r" \(in [^)]*\)", "", b.strip()).replace("\n", "\n  ") + "\n")
            print("  all of it: %s\n  again: %s" % (log, shown(env, cmd)), flush=True)
    return bad


def main():
    runs, jobs, limit, race, only, keep = 300, 4 * len(CPUS), 60.0, True, False, ""
    a, cases = sys.argv[1:], []
    while a:
        w = a.pop(0)
        if w == "--runs": runs = int(a.pop(0))
        elif w == "--jobs": jobs = int(a.pop(0))
        elif w == "--limit": limit = float(a.pop(0))
        elif w == "--slow": Case.slow = float(a.pop(0))
        elif w == "--no-races": race = False
        elif w == "--only-races": only = True
        elif w == "--keep": keep = a.pop(0)
        elif w.startswith("-"): sys.exit("check-threads.py: unknown option " + w)
        elif w.endswith((".sndl", ".pkg")):
            cases.append(w if "/" in w else CASES + w)
        elif os.path.isdir(CASES + w + ".pkg"): cases.append(CASES + w + ".pkg")
        else: cases.append(CASES + w + ".sndl")
    cases = [Case(f) for f in cases or allCases()]
    if TARGET not in ("", "linux-x64", "linux-x64-musl", "linux-x64-glibc"): race = False
    dir = keep or tempfile.mkdtemp(prefix="check-threads-",
        dir="out" if WINDOWS else None)
    os.makedirs(dir, exist_ok=True)
    shutil.rmtree(dir + "/runtime", ignore_errors=True)
    bad = 0
    if not only:
        for c in cases: bad |= stress(c, runs, jobs, limit, dir)
    if race or only: bad |= races(cases, dir)
    if bad: print("the programs are kept in " + dir)
    elif not keep: shutil.rmtree(dir, ignore_errors=True)
    print("%d cases: %s" % (len(cases), "failed" if bad else "all right"))
    sys.exit(bad)


if __name__ == "__main__": main()
