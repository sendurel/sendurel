#!/usr/bin/env python3
# tools/ci/plan.py <level> <reach> [--self-test]
# Prints what a run of the workflow does, as lines
# `name=value` for the outputs of the job `changes`.
# <reach> is what the change can touch, as
# tools/ci/changes.sh sorts it: docs, ext or full.
# <level> is how far the run goes:
#   pr      Linux on x64 alone, for a pull request.
#           The tool may come from the cache
#   all     the seven targets: in the merge queue,
#           for a tag, and for a push to main that
#           did not come through the queue
#   tested  for a push to main of a commit that the
#           queue tested as it is: the tool alone, so
#           that the cache has it for pull requests
# The lines:
#   tools     the targets of the job `tool`, as JSON
#   suites    the targets and parts of `suite`
#   archives  the targets of `archive`
#   mac       what the job `mac` does: `suite`, or
#             `suite archive`, or nothing
#   skip      the jobs that do not run. `all` wants
#             each of these skipped and each other
#             one passed
import json
import sys

OS = {
    "linux-x64-musl": "ubuntu-24.04",
    "linux-x64-glibc": "ubuntu-24.04",
    "linux-arm64-musl": "ubuntu-24.04-arm",
    "linux-arm64-glibc": "ubuntu-24.04-arm",
    "windows-x64": "windows-2025",
    "windows-arm64": "windows-11-arm",
}
FIRST = "linux-x64-musl"
# one machine does all of this target, in the job
# `mac`: a run then waits for one Mac, not for four.
# The workflow names its system
MAC = "macos-arm64"
PARTS = ["1/2", "2/2"]
# the jobs between `changes` and `all`
JOBS = ["tool", "suite", "archive", "checks", "docs", "internals",
        "shadow", "speed", "mac"]


def plan(level, reach):
    if level not in ("pr", "all", "tested") or \
            reach not in ("docs", "ext", "full"):
        raise SystemExit("plan: no such level or reach: %s %s"
                         % (level, reach))
    every = list(OS) if level == "all" else [FIRST]
    mac = []
    if level == "tested":
        tools, suites, archives, run = [FIRST], [], [], ["tool"]
    elif reach == "docs":
        # the pages need one tool to read their examples
        tools, suites, archives = [FIRST], [], []
        run = ["tool", "docs"]
    elif reach == "ext":
        # an extended package is tested on each target;
        # the archive that carries it is made on one
        tools, suites, archives = every, every, [FIRST]
        run = ["tool", "suite", "archive", "checks", "docs"]
        mac = ["suite"]
    else:
        tools, suites, archives = every, every, every
        run = ["tool", "suite", "archive", "checks", "internals", "speed"]
        # not every machine has a shadow stack, so it
        # is asked for before a merge, not at each push
        if level == "all":
            run.append("shadow")
        mac = ["suite", "archive"]
    if level != "all":
        mac = []
    if mac:
        run.append("mac")

    def rows(targets, parts=None):
        return [dict({"target": t, "os": OS[t]},
                     **({"part": p} if p else {}))
                for t in targets for p in (parts or [None])]
    # a matrix with no row is refused, so a job that
    # is skipped still gets one
    return {
        "level": level,
        "reach": reach,
        "tools": rows(tools or [FIRST]),
        "suites": rows(suites or [FIRST], PARTS),
        "archives": rows(archives or [FIRST]),
        "mac": " ".join(mac),
        "skip": " ".join(j for j in JOBS if j not in run),
    }


def self_test():
    bad = 0

    def expect(level, reach, name, want):
        nonlocal bad
        p = plan(level, reach)
        got = p[name] if name in ("skip", "mac") else len(p[name])
        ok = got == want
        bad += not ok
        print("%s %s %s %s: %s" % ("ok  " if ok else "FAIL", level, reach,
                                   name, got))
    expect("pr", "docs", "skip",
           "suite archive checks internals shadow speed mac")
    expect("pr", "docs", "tools", 1)
    expect("pr", "ext", "skip", "internals shadow speed mac")
    expect("pr", "ext", "mac", "")
    expect("pr", "ext", "suites", 2)
    expect("pr", "full", "skip", "docs shadow mac")
    expect("pr", "full", "tools", 1)
    expect("pr", "full", "suites", 2)
    expect("all", "docs", "tools", 1)
    expect("all", "ext", "tools", 6)
    expect("all", "ext", "mac", "suite")
    expect("all", "ext", "skip", "internals shadow speed")
    expect("all", "ext", "suites", 12)
    expect("all", "ext", "archives", 1)
    expect("all", "full", "skip", "docs")
    expect("all", "full", "suites", 12)
    expect("all", "full", "archives", 6)
    expect("all", "full", "mac", "suite archive")
    expect("all", "docs", "mac", "")
    expect("tested", "full", "skip", " ".join(JOBS[1:]))
    expect("tested", "docs", "tools", 1)
    return bad


def main():
    if "--self-test" in sys.argv:
        return 1 if self_test() else 0
    if len(sys.argv) != 3:
        raise SystemExit("usage: plan.py <level> <reach>")
    for k, v in plan(sys.argv[1], sys.argv[2]).items():
        print("%s=%s" % (k, v if isinstance(v, str)
                         else json.dumps(v, separators=(",", ":"))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
