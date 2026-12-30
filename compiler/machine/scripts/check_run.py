# compiler/machine/scripts/check_run.py
# The work of check-run.sh: the outcome of each
# test block on the machine level, against the kept
# outcomes and eval, by file and name. See
# check-run.sh.
import hashlib
import os
import re
import signal
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

EVAL = os.environ.get("EVAL", "out/p3/eval")
MACHINE = os.environ.get("MACHINE", "out/p6/machine")
EVCACHE = os.environ.get("EVCACHE", "out/p6/evcache")
MCACHE = os.environ.get("MCACHE", "")
LIMIT = int(os.environ.get("LIMIT", "300"))
JOBS = int(os.environ.get("JOBS", "0")) or max(1, (os.cpu_count() or 2) - 1)
RUN_OUT = os.environ.get("SNDL_RUN_OUT", "out/p6/check-run-test")
# TARGET=windows-x64 builds the machine's runners
# for Windows (check-windows.sh --suite)
TARGET = os.environ.get("TARGET", "")
# the kept outcomes of tests/check-suite.sh
KEPT = "tests/outcomes/native.txt"
# the files known to end with live objects
LIVE = "compiler/machine/tests/live-objects.txt"


def is_pkg(d):
    return os.path.isfile(os.path.join(d, "package.toml"))


def is_test_package(d):
    if not is_pkg(d):
        return False
    with open(os.path.join(d, "package.toml"), encoding="utf-8") as f:
        return re.search(r'^kind\s*=\s*"test"', f.read(), re.M) is not None


def targets_under(top):
    # package folders whole, other .sndl files one by
    # one, no program that must not compile;
    # tests/foreign needs a C library of the machine,
    # and check-foreign-sample.sh runs it. A package
    # of the suite runs whole, and what its data/ holds
    # beside it, as in tests/check_suite.py
    out = []
    for dirpath, dirnames, filenames in os.walk(top):
        dirnames.sort()
        # a target is named with `/` on Windows too
        dirpath = dirpath.replace(os.sep, "/")
        parts = dirpath.split("/")
        if "reject" in parts or "foreign" in parts[1:]:
            dirnames[:] = []
            continue
        if dirpath != top and is_pkg(dirpath):
            out.append(dirpath)
            dirnames[:] = ["data"] if is_test_package(dirpath) \
                and "data" in dirnames else []
            continue
        for f in sorted(filenames):
            if f.endswith(".sndl"):
                out.append(dirpath + "/" + f)
    return out


def groups():
    gs = []
    for p in sorted(os.listdir("std")):
        if p.startswith(".") or not os.path.isdir("std/" + p):
            continue
        gs.append(("std/" + p, ["std/" + p]))
    by = {}
    for t in targets_under("tests"):
        parts = t.split("/")
        g = "/".join(parts[:3]) if len(parts) > 3 else "/".join(parts[:2])
        by.setdefault(g, []).append(t)
    for g in sorted(by):
        gs.append((g, by[g]))
    return gs


def run(cmd, limit, env=None):
    # the output, and how it ended: "" when it ended
    # by itself, "timed out", or "crashed" (a signal).
    # The command runs in a group of its own, and a
    # limit stops the whole group: a runner left
    # going would keep its file busy, and every
    # later build would fail to write it.
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE,
                         stderr=subprocess.PIPE, text=True,
                         errors="replace", env=env,
                         start_new_session=True)
    try:
        out, err = p.communicate(timeout=limit)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        out, err = p.communicate()
        return (out or "") + (err or ""), "timed out"
    rc = p.returncode
    how = "crashed" if rc < 0 or rc > 2 else ""
    return out + err, how


def tool_id(tool, known={}):
    # the start of the hash of a tool: the outcomes
    # of one tool say nothing of another
    if tool not in known:
        with open(tool, "rb") as f:
            known[tool] = hashlib.sha256(f.read()).hexdigest()[:12]
    return known[tool]


def cache_name(d, g, tool):
    return os.path.join(d, "%s.%s.txt" % (g.replace("/", "_"), tool_id(tool)))


def cached(d, g, tool, make):
    if d:
        keep = cache_name(d, g, tool)
        if os.path.isfile(keep):
            with open(keep) as f:
                return f.read()
    text = make()
    if d:
        os.makedirs(d, exist_ok=True)
        with open(cache_name(d, g, tool), "w") as f:
            f.write(text)
    return text


def one_by_one(tool, targets, env=None, target=""):
    # the output of each target, in their order; JOBS
    # of them run side by side
    pre = ["--target", target] if target else []

    def one(t):
        if env is None:
            text, how = run([tool, "test"] + pre + [t], LIMIT)
        else:
            # a runner in a folder of its own
            folder, name = os.path.split(env["SNDL_RUN_OUT"])
            os.makedirs(folder or ".", exist_ok=True)
            with tempfile.TemporaryDirectory(
                    prefix="check-run-", dir=folder or ".") as d:
                out = os.path.join(d, name).replace(os.sep, "/")
                text, how = run([tool, "test"] + pre + [t], LIMIT,
                                dict(env, SNDL_RUN_OUT=out))
        text = "@@ %s\n%s" % (t, text)
        if t.endswith(".sndl"):
            text = "== %s\n%s" % (t, text)
        if how:
            text += "\n!! %s | %s\n" % (how, t)
        return text

    with ThreadPoolExecutor(JOBS) as pool:
        return "\n".join(pool.map(one, targets))


def files_of(target):
    # what the machine runs for a target: each file
    # under a package's tests/ alone, as `machine test`
    # does in one process, which gets slower with each
    # file; else the target itself
    out = []
    if not target.endswith(".sndl"):
        for dirpath, _, filenames in os.walk(target + "/tests"):
            dirpath = dirpath.replace(os.sep, "/")
            out += [dirpath + "/" + f for f in filenames
                    if f.endswith(".sndl")]
    return sorted(out) or [target]


def live_in(text):
    # target -> the objects alive at its end, when
    # there are any, and the blocks that left some, as
    # (count, name, file): the lines `alive:` of the
    # runner
    out = {}
    cur = ""
    blocks = []
    for l in text.splitlines():
        if l.startswith("@@ "):
            cur = l[3:].strip()
            blocks = []
        m = re.match(r"^alive: (-?\d+) objects? after the test "
                     r"`(.*)`(?: in (.*))?$", l)
        if m:
            path = (m.group(3) or cur).strip().replace("\\", "/")
            blocks.append((int(m.group(1)), m.group(2).strip(), path))
        m = re.match(r"^alive: (-?\d+) objects? at the end of the run$", l)
        if m:
            out[cur] = (int(m.group(1)), blocks)
    return out


def live_known():
    out = {}
    if os.path.isfile(LIVE):
        with open(LIVE) as f:
            for l in f:
                m = re.match(r"^(-?\d+) (\S+)$", l.strip())
                if m:
                    out[m.group(2)] = int(m.group(1))
    return out


def live_check(live, ran, keep):
    # what the files `ran` left live, against the
    # kept list: False when one is new or leaves
    # more. `ran` says of each file whether it ended.
    # `keep` writes the list again.
    known = live_known()
    now = {t: live[t][0] for t in live}
    worse = [t for t in sorted(now) if now[t] > known.get(t, 0)
             or (now[t] < 0 and now[t] != known.get(t, 0))]
    mine = set(t for t in known if ran.get(t, False))
    better = [t for t in sorted(mine)
              if now.get(t, 0) != known[t] and t not in worse]
    print("\n%d files end with live objects, %d known"
          % (len(now), len(mine)))
    if keep:
        rest = {t: n for t, n in known.items() if t not in mine}
        rest.update(now)
        with open(LIVE, "w") as f:
            for t in sorted(rest):
                f.write("%d %s\n" % (rest[t], t))
        print("  written to %s" % LIVE)
        return True
    if worse:
        print("files that leave more objects live than %s says:" % LIVE)
        for t in worse:
            print("  %s: %d, not %d" % (t, now[t], known.get(t, 0)))
            for n, name, _ in live[t][1]:
                print("    %s: %s" % (n, name))
    if better:
        print("files that leave fewer (--keep-live writes the list):")
        for t in better:
            print("  %s: %d, not %d" % (t, now.get(t, 0), known[t]))
    return not worse


LINE = re.compile(r"^(pass|fail|not built|skip|xfail)\s+(.*)$")


def names_with_colon(path, known={}):
    # the names of a file's test blocks that hold ": ",
    # which also stands before the message of a failure
    if path not in known:
        try:
            with open(path, encoding="utf-8") as f:
                ns = re.findall(r'^test "(.*)"', f.read(), re.M)
        except OSError:
            ns = []
        known[path] = [n for n in ns if ": " in n]
    return known[path]


def split_name(path, rest):
    for n in names_with_colon(path):
        if rest == n or rest.startswith(n + ": "):
            return n, rest[len(n) + 2:]
    name, _, detail = rest.partition(": ")
    return name, detail


def parse(text):
    # (file, name) -> (outcome, detail); the files that
    # stopped (a crash, a limit)
    blocks = {}
    stopped = {}
    cur = None
    last_file = None
    for l in text.splitlines():
        if l.startswith("== "):
            cur = l[3:].strip()
            last_file = cur
            continue
        if l.startswith("!! "):
            how, _, f = l[3:].partition(" | ")
            stopped[f.strip() or last_file] = how.strip()
            continue
        m = LINE.match(l)
        if not m or cur is None:
            continue
        rest = m.group(2)
        if ": " in rest and m.group(1) != "pass":
            name, detail = split_name(cur, rest)
        else:
            name, detail = rest, ""
        blocks[(cur, name.strip())] = (m.group(1), detail)
    return blocks, stopped


def passed(o):
    return o in ("pass", "skip", "xfail")


def kept():
    # the blocks that do not pass, as (file, name) ->
    # outcome, and the files with no outcome at all
    out = {}
    none = set()
    if not os.path.isfile(KEPT):
        return out, none
    with open(KEPT, encoding="utf-8") as f:
        cur = ""
        for l in f:
            l = l.rstrip("\n")
            if l.startswith("  "):
                o, _, name = l.strip().partition("\t")
                if name == "(the run)":
                    none.add(cur)
                else:
                    out[(cur, name)] = o
            elif not l.startswith("#"):
                cur, _, n = l.partition("\t")
                if n == "none":
                    none.add(cur)
    return out, none


def has_tests(path):
    with open(path, encoding="utf-8") as f:
        return re.search(r'^test "', f.read(), re.M) is not None


def silent(text, targets, blocks):
    # the targets that printed no test block, with the
    # first line each gave: a build that stopped
    seen = set(f for f, _ in blocks)
    out = []
    for t in targets:
        if any(f == t or f.startswith(t + "/") for f in seen):
            continue
        part = text.split("== %s\n" % t, 1)
        body = part[1].split("\n== ", 1)[0] if len(part) == 2 else ""
        lines = [l for l in body.splitlines()
                 if l.strip() and not l.startswith("tests: ")]
        out.append((t, lines[0][:160] if lines else "no test block"))
    return out


def main(args):
    only = [a for a in args if not a.startswith("--")]
    if "--targets" in args:
        # the targets of each group, one a line
        for g, targets in groups():
            if only and not any(g == o or g.startswith(o + "/")
                                for o in only):
                continue
            for t in targets:
                print(t)
        return 0
    use_eval = os.path.isfile(EVAL)
    env = dict(os.environ)
    env["SNDL_RUN_OUT"] = RUN_OUT
    # freed memory is filled, so a use of it shows,
    # and each block, and the end, say what is live
    env["SNDL_POISON"] = "1"
    env["SNDL_LIVE"] = "1"
    env["SNDL_LIVE_BLOCKS"] = "1"
    live = {}
    ran = {f: False for _, ts in groups() for t in ts for f in files_of(t)}

    names = ["blocks", "passed", "known", "worse", "evsame",
             "crashed", "timedout"]
    tot = {k: 0 for k in names}
    known, none = kept()
    worse = []
    better = []
    stops = []
    quiet = []
    for g, targets in groups():
        if only and not any(g == o or g.startswith(o + "/") for o in only):
            continue
        ev = {}
        if use_eval:
            ev, _ = parse(cached(EVCACHE, g, EVAL,
                                 lambda: one_by_one(EVAL, targets)))
        files = [f for t in targets for f in files_of(t)]
        mtext = cached(MCACHE, g, MACHINE,
                       lambda: one_by_one(MACHINE, files, env, TARGET))
        mc, mstop = parse(mtext)
        # a file of a package that has test blocks and
        # printed none is named, as a target is
        mute = silent(mtext, files, mc)
        quiet += [(f, why) for f, why in mute
                  if f in targets or has_tests(f)]
        # one that stopped or was not built says
        # nothing of what it leaves
        ended = set(files) - set(mstop) - set(f for f, _ in mute)
        ran.update((f, True) for f in ended)
        live.update((f, n) for f, n in live_in(mtext).items() if f in ended)
        row = {k: 0 for k in names}
        for key in sorted(mc):
            om = mc[key]
            row["blocks"] += 1
            if passed(om[0]):
                row["passed"] += 1
                if key in known:
                    better.append(key)
            elif known.get(key) == om[0]:
                row["known"] += 1
            else:
                row["worse"] += 1
                worse.append((key, om))
            if use_eval and ev.get(key, ("missing", ""))[0] == om[0]:
                row["evsame"] += 1
        row["crashed"] = sum(1 for v in mstop.values() if v == "crashed")
        row["timedout"] = sum(1 for v in mstop.values()
                              if v.startswith("timed"))
        stops += sorted(mstop.items())
        for k in names:
            tot[k] += row[k]
        ev_col = (" %4d same as eval" % row["evsame"]) if use_eval else ""
        print("%-26s %4d blocks %4d passed %3d known not to %3d worse%s "
              "%2d crashed %2d timed out"
              % (g, row["blocks"], row["passed"], row["known"],
                 row["worse"], ev_col, row["crashed"], row["timedout"]),
              flush=True)
    new_quiet = [(f, why) for f, why in quiet if f not in none]
    if worse:
        print("\nblocks that do not pass, and %s does not say so:" % KEPT)
        for (f, name), om in worse:
            print("  %s: %s: %s %s" % (f, name, om[0], om[1][:160]))
    if better:
        print("\nblocks that pass, and %s says they do not:" % KEPT)
        for f, name in better:
            print("  %s: %s" % (f, name))
    if quiet:
        print("\ntargets with no test block:")
        for f, why in quiet:
            print("  %s: %s%s" % (f, why, " (known)" if f in none else ""))
    if stops:
        print("\ntargets that crashed or timed out:")
        for f, how in stops:
            print("  %s: %s" % (f, how))
    ev_tot = (", %d same as eval" % tot["evsame"]) if use_eval else \
        ", eval not run (no %s)" % EVAL
    print("\nall %d blocks: %d passed, %d known not to, %d worse%s, "
          "%d crashed, %d timed out"
          % (tot["blocks"], tot["passed"], tot["known"], tot["worse"],
             ev_tot, tot["crashed"], tot["timedout"]))
    ok = live_check(live, ran, "--keep-live" in args)
    why = []
    if worse:
        why.append("%d blocks are worse" % len(worse))
    if stops:
        why.append("%d targets crashed or timed out" % len(stops))
    if new_quiet:
        why.append("%d targets with no test block are not in %s"
                   % (len(new_quiet), KEPT))
    if not ok:
        why.append("more objects are left live")
    if why:
        print("check-run: exit 1: " + "; ".join(why))
    return 1 if why else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
