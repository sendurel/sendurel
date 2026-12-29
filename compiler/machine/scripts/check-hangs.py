#!/usr/bin/env python3
# compiler/machine/scripts/check-hangs.py
#     [--runs N] [--jobs N] [--limit SECONDS]
#     [--signal MS] [--code N] -- <command>...
# Runs one command many times, many at once, to
# find a hang that comes and goes. With more jobs
# than processors the machine is loaded.
#
# A run past the limit is a hang. For it and each
# program under it: its state, the system call it
# waits in, its open files, and its stack when gdb
# is there. Then it is ended. The exit code of the
# others must be --code (0).
#
# With --signal, each run gets Ctrl+C at a random
# time within MS; it may end with 130 too, or by
# the signal itself, before the handler is there.
# Linux only. check-threads.py uses `tree` and
# `look` too.
import os, random, signal, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor

def read(p):
    try:
        with open(p, errors="replace") as f: return f.read().strip()
    except OSError as e: return "(%s)" % e.strerror


def tree(pid):
    ps = [pid]
    for q in read("/proc/%d/task/%d/children" % (pid, pid)).split():
        if q.isdigit(): ps += tree(int(q))
    return ps


def look(pid):
    d = "/proc/%d/" % pid
    out = ["%d %s" % (pid, read(d + "cmdline").replace("\0", " ")[:200])]
    for l in read(d + "status").split("\n"):
        if l.split(":")[0] in ("State", "PPid", "SigPnd", "ShdPnd", "SigBlk"):
            out.append("  " + l)
    out.append("  times " + " ".join(read(d + "stat").rsplit(")")[-1].split()[11:15]))
    # the threads beside the first
    for t in sorted(os.listdir(d + "task")) if os.path.isdir(d + "task") else []:
        if t != str(pid):
            out.append("  thread %s %s  syscall %s" % (t, read(d + "task/" + t
                + "/stat").rsplit(")")[-1].split()[:1], read(d + "task/" + t + "/syscall")))
    out.append("  syscall " + read(d + "syscall") + "  wchan " + read(d + "wchan"))
    try:
        for f in sorted(os.listdir(d + "fd"), key=int):
            out.append("  fd %s %s" % (f, os.readlink(d + "fd/" + f)))
    except OSError: pass
    try:
        g = subprocess.run(["gdb", "-p", str(pid), "-batch", "-nx", "-ex", "thread apply all bt 30",
            "-ex", "info registers", "-ex", "x/6i $pc"], capture_output=True,
            text=True, timeout=60).stdout.split("\n")
        out += ["  | " + l for l in g if l and not l.startswith("warning")]
    except (OSError, subprocess.TimeoutExpired): pass
    return "\n".join(out)


def main():
    runs, jobs, limit, sigms, want = 200, 4 * (os.cpu_count() or 1), 60, 0, 0
    a = sys.argv[1:]
    while a and a[0] != "--":
        if a[0] == "--runs": runs = int(a[1])
        elif a[0] == "--jobs": jobs = int(a[1])
        elif a[0] == "--limit": limit = float(a[1])
        elif a[0] == "--signal": sigms = float(a[1])
        elif a[0] == "--code": want = int(a[1])
        else: sys.exit("check-hangs.py: unknown option " + a[0])
        a = a[2:]
    cmd = a[1:]
    if not cmd: sys.exit("check-hangs.py: no command after `--`")

    def one(i):
        t = time.time()
        p = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, start_new_session=True)
        if sigms:
            time.sleep(random.random() * sigms / 1000)
            if p.poll() is None: os.killpg(p.pid, signal.SIGINT)
        try:
            out, _ = p.communicate(timeout=limit)
        except subprocess.TimeoutExpired:
            print("HANG run %d after %.0f s" % (i, time.time() - t))
            print("\n".join(look(q) for q in tree(p.pid)), flush=True)
            os.killpg(p.pid, signal.SIGKILL)
            p.communicate()
            return "hang", limit
        ok = p.returncode == want or sigms and p.returncode in (130, -2)
        if not ok:
            print("run %d: exit %d\n%s" % (i, p.returncode,
                out.decode(errors="replace")[-600:]), flush=True)
        return ("ok" if ok else "bad"), time.time() - t

    with ThreadPoolExecutor(jobs) as ex: rs = list(ex.map(one, range(runs)))
    n = lambda k: sum(r[0] == k for r in rs)
    print("%d runs, %d at once: %d end as they should, %d end otherwise, %d hang; "
        "the longest %.1f s" % (runs, jobs, n("ok"), n("bad"), n("hang"),
        max(r[1] for r in rs)))
    sys.exit(n("bad") + n("hang") > 0)


if __name__ == "__main__": main()
