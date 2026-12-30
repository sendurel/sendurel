#!/usr/bin/env python3
# compiler/machine/scripts/check-processors.py
# The number of threads of `threadPool()`: the
# processors the program may use (the runtime's
# procs_linux.sndl). The program of
# compiler/machine/tests/processors.d/count.pkg
# prints it, and is run
#   - plain: the count of the system;
#   - under `taskset`, on 1 and on 2 processors;
#   - with SNDL_CGROUP set to each folder of
#     processors.d/samples/: the files of a
#     control group as a kernel shows them, with
#     the limit in `expect`, 0 for none;
#     A sample with a file `limits` is run once
#     more, for the limits of processors, memory
#     and tasks that the effect `Host` gives;
#   - in a real control group of the first or the
#     second version with a quota, when the
#     machine lets the script make one (as root).
# The number must be the smaller of the limit and
# the processors of the run, at least 1 and at
# most 255. MACHINE names the tool (out/p6/machine),
# TARGET the target, RUNNER what runs the program
# (qemu-aarch64 ...). PROG=file takes a program
# already built. On another system than Linux only
# the plain run is made, against COUNT when it is
# set. Run from the root.
import os
import shutil
import subprocess
import sys
import tempfile

D = "compiler/machine/tests/processors.d"
machine = os.environ.get("MACHINE", "out/p6/machine")
target = os.environ.get("TARGET", "")
runner = os.environ.get("RUNNER", "").split()
tmp = tempfile.mkdtemp()
prog = os.environ.get("PROG", "")
if not prog:
    prog = os.path.join(tmp, "count")
    if target.startswith("windows"):
        prog += ".exe"
    cmd = [machine, "build"]
    if target:
        cmd += ["--target", target]
    cmd += ["-o", prog, D + "/count.pkg"]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print("processors: the program does not build")
        print(r.stdout + r.stderr)
        sys.exit(1)

failed = 0
total = 0


def run(before, env, words=()):
    e = dict(os.environ)
    e.pop("SNDL_CGROUP", None)
    e.update(env)
    r = subprocess.run(before + runner + [prog] + list(words),
                       capture_output=True, text=True, env=e, timeout=60)
    out = r.stdout.strip()
    if r.returncode == 0 and words:
        return out, ""
    if r.returncode != 0 or not out.isdigit():
        return -1, (r.stdout + r.stderr).strip()[:300]
    return int(out), ""


def check(name, want, before=(), env=None):
    global failed, total
    total += 1
    got, text = run(list(before), env or {})
    if got == want:
        print("  ok    %-22s %d" % (name, got))
    else:
        failed += 1
        print("  FAIL  %-22s %d, not %d %s" % (name, got, want, text))


def bound(n):
    return max(1, min(255, n))


linux = sys.platform.startswith("linux") and not target.startswith(
    ("windows", "macos"))
if not linux:
    got, text = run([], {})
    want = os.environ.get("COUNT", "")
    total = 1
    if got < 1 or got > 255 or (want and got != int(want)):
        failed = 1
        print("  FAIL  plain %d %s %s" % (got, want, text))
    else:
        print("  ok    plain %d" % got)
    print("processors: %d of %d" % (total - failed, total))
    sys.exit(1 if failed else 0)

mine = sorted(os.sched_getaffinity(0))
check("plain", bound(len(mine)))
if shutil.which("taskset"):
    for k in (1, 2):
        if len(mine) >= k:
            cpus = ",".join(str(c) for c in mine[:k])
            check("taskset %d" % k, k, ["taskset", "-c", cpus])
for name in sorted(os.listdir(D + "/samples")):
    root = os.path.join(D, "samples", name)
    limit = int(open(root + "/expect").read())
    want = len(mine) if limit == 0 else min(limit, len(mine))
    check(name, bound(want), env={"SNDL_CGROUP": os.path.abspath(root)})
    # the limit and a restriction together
    if shutil.which("taskset") and limit > 1:
        check(name + ", taskset 1", 1, ["taskset", "-c", str(mine[0])],
              env={"SNDL_CGROUP": os.path.abspath(root)})
    if os.path.exists(root + "/limits"):
        want = open(root + "/limits").read().strip()
        total += 1
        got, text = run([], {"SNDL_CGROUP": os.path.abspath(root)}, ["limits"])
        if got == want:
            print("  ok    %-22s %s" % (name + ", limits", got))
        else:
            failed += 1
            print("  FAIL  %-22s %s, not %s %s"
                  % (name + ", limits", got, want, text))


# A real group: made under the group of this
# process, given a quota, and the program is
# started in it. Each case is (quota, period,
# processors).
def real():
    first = second = None
    for line in open("/proc/self/cgroup"):
        _, ctl, path = line.rstrip("\n").split(":", 2)
        if "cpu" in ctl.split(","):
            first = path
        if ctl == "":
            second = path
    for line in open("/proc/self/mountinfo"):
        w = line.split()
        dash = w.index("-")
        kind, opts = w[dash + 1], w[dash + 3].split(",")
        if kind == "cgroup" and "cpu" in opts and first is not None:
            if w[3] == "/" or first.startswith(w[3]):
                rel = first if w[3] == "/" else first[len(w[3]):]
                return 1, w[4] + rel.rstrip("/")
    for line in open("/proc/self/mountinfo"):
        w = line.split()
        dash = w.index("-")
        if w[dash + 1] == "cgroup2" and second is not None:
            if w[3] == "/" or second.startswith(w[3]):
                rel = second if w[3] == "/" else second[len(w[3]):]
                return 2, w[4] + rel.rstrip("/")
    return 0, ""


def in_group(group, k, quota, period):
    if k == 1:
        open(group + "/cpu.cfs_period_us", "w").write(str(period))
        open(group + "/cpu.cfs_quota_us", "w").write(str(quota))
    else:
        open(group + "/cpu.max", "w").write("%d %d" % (quota, period))
    procs = group + "/cgroup.procs"
    return ["sh", "-c", 'echo $$ > "$0" && exec "$@"', procs]


k, base = real()
made = []
try:
    if k == 0:
        raise OSError("no group of the processor is mounted")
    outer = base + "/sndl-check-%d" % os.getpid()
    os.mkdir(outer)
    made.append(outer)
    if k == 2:
        # a group with processes has no groups of
        # its own that are controlled, so this only
        # works where the base has none
        open(base + "/cgroup.subtree_control", "w").write("+cpu")
    inner = outer + "/inner"
    cases = [(150000, 100000, 2), (100000, 100000, 1), (30000, 100000, 1),
             (250000, 100000, 3), (20000, 10000, 2)]
    for quota, period, n in cases:
        before = in_group(outer, k, quota, period)
        want = bound(min(n, len(mine)))
        check("group v%d %d/%d" % (k, quota, period), want, before)
    # the limit of the group above counts
    if k == 2:
        open(outer + "/cgroup.subtree_control", "w").write("+cpu")
    os.mkdir(inner)
    made.append(inner)
    in_group(outer, k, 100000, 100000)
    before = in_group(inner, k, 300000 if k == 2 else -1, 100000)
    check("group v%d, the one above" % k, 1, before)
except OSError as e:
    print("  no real control group here: %s" % e)
finally:
    for g in reversed(made):
        try:
            os.rmdir(g)
        except OSError:
            pass

shutil.rmtree(tmp, ignore_errors=True)
print("processors: %d of %d" % (total - failed, total))
sys.exit(1 if failed else 0)
