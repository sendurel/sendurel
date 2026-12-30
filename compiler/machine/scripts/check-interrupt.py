# compiler/machine/scripts/check-interrupt.py
# Sends signals to the programs of tests/interrupt and
# compares the exit code and the standard output.
#
#   python3 check-interrupt.py [name...]
#
# SNDL_MACHINE names the compiler, SNDL_FLAGS its extra
# flags, SNDL_RUN what runs a program (qemu). For
# Windows programs SNDL_SEND is the command of
# send-ctrl.exe, with Wine before it where there is no
# Windows, and a program marked `// linux: only` is
# left out. One marked `// wine: not` is left out
# under Wine alone: Wine does not end a read of a
# pipe that waits.
#
# SNDL_EVAL names the interpreter (compiler/eval/tools),
# built by the native compiler: it runs the programs in
# place of a compiler. Its time is virtual and it runs
# a pool on one thread, so a program marked
# `// real: only` is left out.
#
# The head of a program says what to do:
#   // send: INT ready       after "ready" on stderr
#   // send: TERM ready 200  and 200 ms more
#   // send: INT 200         200 ms after the last one
#   // send: LINE ready      a line on the standard
#                            input, which then ends
#   // ignore: INT           started to ignore it
#   // how: test              the test blocks of the
#                            file, not its main
#   // exit: 130
#   // last: closed          only the last line counts
#   // error: bug: late      a text on stderr
#   // real: only            it waits for real time
#                            or needs its threads
import concurrent.futures as cf, os, signal, subprocess
import re, sys, threading, time

here = os.path.dirname(os.path.abspath(__file__))
root = os.path.abspath(os.path.join(here, "../../.."))
tests = os.path.join(here, "../tests/interrupt")
out = os.environ.get("SNDL_RUN_OUT",
                     os.path.join(root, "out/interrupt"))
machine = os.environ.get("SNDL_MACHINE", "out/p6/machine")
flags = os.environ.get("SNDL_FLAGS", "").split()
runner = os.environ.get("SNDL_RUN", "").split()
interp = os.environ.get("SNDL_EVAL", "")
sender = os.environ.get("SNDL_SEND", "").split()
LIMIT = 20


def head(path):
    h = {"send": [], "ignore": [], "exit": 0, "last": None, "error": "",
         "how": "run"}
    for line in open(path):
        if not line.startswith("// "):
            break
        key, _, val = line[3:].strip().partition(": ")
        if key in ("send", "ignore"):
            h[key].append(val.split())
        elif key == "exit":
            h["exit"] = int(val)
        elif key in ("linux", "real"):
            pass
        elif key in ("last", "error", "how"):
            h[key] = val
    return h


def check(name):
    src = os.path.join(tests, name + ".sndl")
    h = head(src)
    exe = os.path.join(out, name + ".exe" * bool(sender))
    build = [machine, "build", *flags, "-o", exe, src]
    env = dict(os.environ)
    if h["how"] == "test":
        # `test` leaves the program behind, and runs it with
        # no input, so its test does not wait
        build = [machine, "test", *flags, src]
        env["SNDL_RUN_OUT"] = exe
    b = None if interp else subprocess.run(
        build, cwd=root, capture_output=True, text=True, env=env)
    if b and b.returncode != 0:
        return "not built: " + (b.stderr + b.stdout)[:400]
    if sender:
        steps = []
        for sig, *when in h["send"]:
            steps += [w if w.isdigit() else "=" + w
                      for w in when]
            steps.append({"INT": "C", "BREAK": "B",
                          "LINE": "L"}[sig])
        cmd = sender + [os.path.relpath(exe, root)] + steps
        h["send"] = []
    elif interp:
        cmd = [interp, h["how"], src]
    else:
        cmd = runner + [exe]
    ignored = [getattr(signal, "SIG" + s[0])
               for s in h["ignore"]]

    # a script in the background is started to ignore
    # INT, and what it starts would do so too
    def before():
        for s in [signal.SIGINT, signal.SIGTERM]:
            signal.signal(s, signal.SIG_IGN if s in ignored
                          else signal.SIG_DFL)

    p = subprocess.Popen(cmd, cwd=root, stdin=subprocess.PIPE,
                         stdout=subprocess.PIPE,
                         stderr=subprocess.PIPE,
                         preexec_fn=before)
    got, err = [], bytearray()
    news = threading.Condition()

    def errors():
        while b := os.read(p.stderr.fileno(), 4096):
            with news:
                err.extend(b)
                news.notify_all()

    ts = [threading.Thread(target=errors),
          threading.Thread(
              target=lambda: got.append(p.stdout.read()))]
    for t in ts:
        t.start()
    for sig, *when in h["send"]:
        for w in when:
            if w.isdigit():
                time.sleep(int(w) / 1000)
                continue
            with news:
                news.wait_for(lambda: w.encode() in err, LIMIT)
        if sig == "LINE":
            p.stdin.write(b"line\n")
            p.stdin.close()
        else:
            p.send_signal(getattr(signal, "SIG" + sig))
    start = time.time()
    try:
        code = p.wait(LIMIT)
    except subprocess.TimeoutExpired:
        p.kill()
        code = "timed out"
    took = time.time() - start
    if not p.stdin.closed:
        p.stdin.close()
    for t in ts:
        t.join(5)
    text = got[0].decode() if got else "?"
    text = text.replace("\r\n", "\n")
    bad = []
    if code != h["exit"]:
        bad.append(f"exit {code}, not {h['exit']}")
    if took > 5:
        bad.append(f"took {took:.1f} s")
    if h["last"] is not None:
        if text.splitlines()[-1:] != [h["last"]]:
            bad.append(f"last line {text[-80:]!r}")
    elif text != open(src[:-5] + ".out").read():
        bad.append(f"output {text[:200]!r}")
    if h["error"].encode() not in err:
        bad.append(f"no {h['error']!r} on stderr")
    if b"not reached" in err or b"cancel" in err:
        bad.append("stderr")
    if bad:
        bad.append(f"stderr {bytes(err)[-300:]!r}")
    return "; ".join(bad)


names = sys.argv[1:] or sorted(
    f[:-5] for f in os.listdir(tests) if f.endswith(".sndl"))
if sender:
    names = [n for n in names if "// linux: only" not in
             open(os.path.join(tests, n + ".sndl")).read()]
if any("wine" in x.lower() for x in sender):
    names = [n for n in names if "// wine: not" not in
             open(os.path.join(tests, n + ".sndl")).read()]
if sender:
    # the sender of Windows knows Ctrl+C, Ctrl+Break
    # and a line: a case that sends another signal is
    # left out there
    def sendable(n):
        text = open(os.path.join(tests, n + ".sndl")).read()
        sent = re.findall(r"^// send: (\w+)", text, re.M)
        return all(w in ("INT", "BREAK", "LINE") for w in sent)
    names = [n for n in names if sendable(n)]
else:
    # Ctrl+Break is a key of Windows
    names = [n for n in names if "// send: BREAK" not in
             open(os.path.join(tests, n + ".sndl")).read()]
if interp:
    names = [n for n in names if "// real: only" not in
             open(os.path.join(tests, n + ".sndl")).read()]
os.makedirs(out, exist_ok=True)
failed = 0
with cf.ThreadPoolExecutor(4) as pool:
    for name, why in zip(names, pool.map(check, names)):
        print(name, why or "ok", flush=True)
        failed += bool(why)
print(f"{len(names) - failed} of {len(names)} passed")
sys.exit(failed != 0)
