# std/cli/scripts/check-completion.py
# Completes lines of the program completion.sndl in
# the real shells, and compares what each offers with
# what it should. A shell that is not on the machine
# is left out and named.
#
#   sndl build std/cli/scripts/completion.sndl -o c
#   python3 std/cli/scripts/check-completion.py c
#
# PWSH names PowerShell when it is not on the path.
# bash and zsh are driven through a terminal, as a
# user does. fish and PowerShell say what they would
# offer when asked.
import os
import pty
import re
import select
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor

tool = os.path.abspath(sys.argv[1])
FILES = ["alpha.txt", "beta.txt"]
# the program, the line, what is offered
CASES = [
    ("vcs", "vcs ", ["add", "remote", "status"]),
    ("vcs", "vcs -v ", ["add", "remote", "status"]),
    ("vcs", "vcs -v re", ["remote"]),
    ("vcs", "vcs --ver", ["--verbose"]),
    ("vcs", "vcs --", ["--verbose", "--dir", "--help"]),
    ("vcs", "vcs -C ", FILES),
    ("vcs", "vcs -vC ", FILES),
    ("vcs", "vcs --dir ", FILES),
    ("vcs", "vcs --dir=al", ["alpha.txt"]),
    ("vcs", "vcs --dir=", FILES),
    ("vcs", "vcs --dir=x st", ["status"]),
    # a value is no subcommand
    ("vcs", "vcs -C add re", ["remote"]),
    ("vcs", "vcs -Cadd re", ["remote"]),
    ("vcs", "vcs add ", FILES),
    ("vcs", "vcs add alpha.txt b", ["beta.txt"]),
    ("vcs", "vcs add --", ["--dry-run", "--mode", "--help"]),
    ("vcs", "vcs add --dry-run --mo", ["--mode"]),
    ("vcs", "vcs add -m ", FILES),
    ("vcs", "vcs remote ", ["list", "drop"]),
    ("vcs", "vcs -v remote d", ["drop"]),
    ("vcs", "vcs remote drop --w", ["--why"]),
    ("vcs", "vcs remote drop --why ", FILES),
    ("vcs", "vcs remote drop --why list al", ["alpha.txt"]),
    ("plain-tool", "plain-tool ", FILES),
    ("plain-tool", "plain-tool --o", ["--out"]),
    ("plain-tool", "plain-tool -lo ", FILES),
    ("plain-tool", "plain-tool -- al", ["alpha.txt"]),
]
WORDS = sorted({w for c in CASES for w in c[2]}
               | {"-v", "-C", "-h", "-n", "-m", "-l", "-o"})


def script(program, shell):
    return subprocess.run([tool, program, shell], check=True,
                          capture_output=True, text=True).stdout


def session(command, setup, case, tabs, wait):
    """What a terminal shows after the line and the tabs."""
    program, line, _ = case
    pid, fd = pty.fork()
    if pid == 0:
        os.environ.update(TERM="dumb", PS1="", COLUMNS="200")
        os.execvp(command[0], command)
    seen = b""

    def read(until, limit):
        nonlocal seen
        end = time.time() + limit
        while time.time() < end:
            if select.select([fd], [], [], 0.05)[0]:
                try:
                    seen += os.read(fd, 65536)
                except OSError:
                    return
                end = max(end, time.time() + 0.1)
            if until and until in seen:
                return
    os.write(fd, (setup + "\necho rea''dy\n").encode())
    read(b"ready", 10)
    read(None, 0.2)
    seen = b""
    os.write(fd, line.encode() + b"\t" * tabs)
    read(None, wait)
    os.write(fd, b"\x03\x04")
    os.close(fd)
    os.waitpid(pid, 0)
    return seen.decode(errors="replace")


def bash(case, folder):
    text = session(
        ["bash", "--norc", "--noprofile", "-i"],
        "bind 'set enable-bracketed-paste off'; "
        "bind 'set completion-query-items 0'; "
        "bind 'set page-completions off'; "
        f"source {folder}/{case[0]}.bash", case, 2, 0.4)
    return shown(text, case[1])


def zsh(case, folder):
    text = session(
        ["zsh", "-f", "-i"],
        "PS1=; LISTMAX=0; autoload -U compinit; "
        f"compinit -u -d {folder}/.dump; "
        f"source {folder}/{case[0]}.zsh", case, 1, 0.6)
    return shown(text, case[1])


def shown(text, line):
    """The words on the screen, without the typed ones."""
    text = re.sub(r"\x1b\[[0-9;?]*[a-zA-Z]", "", text)
    out = []
    whole = line.rsplit(" ", 1)[1]
    whole = whole.split("=", 1)[-1]
    before = line[:len(line) - len(whole)]
    rest = text.replace("\x07", "")
    # what was typed is echoed, and then grows
    rest = rest.replace(before, " ")
    for word in re.split(r"\s+", rest):
        # zsh writes the equals sign of an option
        word = word.rstrip("=")
        if word in WORDS and word != whole:
            out.append(word)
    return out


def fish(case, folder):
    r = subprocess.run(
        ["fish", "--no-config", "-c",
         f"source {folder}/{case[0]}.fish; "
         f"complete -C '{case[1]}'"],
        capture_output=True, text=True)
    out = []
    for row in r.stdout.splitlines():
        word = row.split("\t")[0]
        out.append(word.split("=", 1)[-1] if "=" in case[1] else word)
    return out + ([r.stderr] if r.stderr else [])


def powershell(cases, folder):
    ask = ["$ErrorActionPreference = 'Stop'"]
    for p in ("vcs", "plain-tool"):
        ask.append(f". {folder}/{p}.ps1")
    for _, line, _ in cases:
        ask.append(
            f"(TabExpansion2 '{line}' {len(line)}).CompletionMatches"
            " | ForEach-Object { $_.ListItemText } | Join-String -Separator ' '"
            " | ForEach-Object { \"> $_\" }")
    r = subprocess.run(
        [PWSH, "-NoProfile", "-Command", "\n".join(ask)],
        capture_output=True, text=True)
    rows = [l[2:].split() for l in r.stdout.splitlines()
            if l.startswith(">")]
    if r.stderr or len(rows) != len(cases):
        print(r.stdout, r.stderr)
    return rows


PWSH = os.environ.get("PWSH") or shutil.which("pwsh")
bad = 0
with tempfile.TemporaryDirectory() as folder:
    for p in ("vcs", "plain-tool"):
        for shell, end in (("bash", "bash"), ("zsh", "zsh"),
                           ("fish", "fish"), ("powershell", "ps1")):
            with open(f"{folder}/{p}.{end}", "w") as f:
                f.write(script(p, shell))
    work = folder + "/work"
    os.mkdir(work)
    for name in FILES:
        open(f"{work}/{name}", "w").close()
    os.chdir(work)
    found = {}
    for name, run in (("bash", bash), ("zsh", zsh), ("fish", fish)):
        if shutil.which(name):
            with ThreadPoolExecutor(4) as pool:
                found[name] = list(pool.map(
                    lambda c: run(c, folder), CASES))
        else:
            print(f"{name}: not on this machine")
    if PWSH:
        found["powershell"] = powershell(CASES, folder)
    else:
        print("powershell: not on this machine")
    for name, rows in found.items():
        wrong = 0
        for case, got in zip(CASES, rows):
            want = set(case[2])
            # a script may also offer short names
            extra = {w for w in set(got) - want
                     if not re.fullmatch(r"-\w", w)}
            if name in ("fish", "powershell"):
                # these two show a path from the folder
                extra = {w for w in extra
                         if w.removeprefix("./") not in want}
            if not want <= {w.removeprefix("./") for w in got} or extra:
                wrong += 1
                print(f"FAIL {name}: {case[1]!r} offers "
                      f"{sorted(set(got))}, not {sorted(want)}")
        print(f"{name}: {len(rows) - wrong} of {len(CASES)} lines")
        bad += wrong + len(CASES) - len(rows)
sys.exit(1 if bad else 0)
