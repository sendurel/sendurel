#!/usr/bin/env python3
"""std/terminal/scripts/check-screen.py <program> [seed] [count]

Writes random text and escape codes to tmux and to
the package's Screen, and compares the two pictures
and the places of the cursor. <program> is
tools/screen.sndl, built. Needs tmux.

Some things are left out, where tmux differs from
xterm and Screen does as xterm: a code that starts
from a full row, one that cuts a wide character in
two, a backspace in the first column, rows put in
outside the rows that scroll, and more places put in
than the row has.

  sndl build -o out/screen std/terminal/tools/screen.sndl
  python3 std/terminal/scripts/check-screen.py out/screen
"""
import os
import random
import subprocess
import sys
import tempfile
import time

TMUX = ["tmux", "-L", f"screen{os.getpid()}", "-f", "/dev/null"]


def piece(rnd, rows, columns, wide):
    e = "\x1b["
    n = lambda top: rnd.choice(["", str(rnd.randint(1, top + 2))])
    place = lambda: f"{e}{n(rows)};{n(columns)}H"
    words = [
        lambda: "".join(rnd.choice("abcXYZ 01") for _ in
                        range(rnd.randint(1, columns + 3))),
        lambda: rnd.choice(["e\u0301", "ű"]),
        lambda: rnd.choice(["\n", "\r"]),
        lambda: f"{e}{rnd.choice(['', '1', '31;4', '38;5;9'])}m",
    ]
    if wide:
        return rnd.choice(words + [
            lambda: rnd.choice(["日本", "한글x", "👍"])])()
    return rnd.choice(words + [
        place,
        lambda: place() + "\t",
        lambda: f"{e}{n(rows)};3H\b",
        lambda: place() + f"{e}{n(rows)}{rnd.choice('ABEFdST')}",
        lambda: f"{e}r" + place() + f"{e}{n(rows)}{rnd.choice('LM')}",
        lambda: place() + f"{e}{n(columns)}{rnd.choice('CDGPX')}",
        lambda: f"{e}{n(rows)};2H{e}{rnd.choice(['', '2'])}@",
        lambda: place()
        + f"{e}{rnd.choice(['', '0', '1', '2'])}{rnd.choice('JK')}",
        lambda: f"{e}{rnd.randint(1, rows)};{rnd.randint(1, rows)}r",
        lambda: place() + rnd.choice(["\x1b7", "\x1b8", "\x1bM"]),
        lambda: e + "?1049h" + place() + "full" + e + "?1049l",
    ])()


def tmux(*args):
    return subprocess.run(TMUX + list(args), check=True,
                          capture_output=True, text=True).stdout


def by_tmux(path, rows, columns):
    done = path + ".done"
    tmux("new-session", "-d", "-x", str(columns), "-y", str(rows),
         f"stty -echo; cat {path}; touch {done}; sleep 100")
    while not os.path.exists(done):
        time.sleep(0.01)
    time.sleep(0.05)
    text = tmux("capture-pane", "-p")
    at = tmux("display-message", "-p", "#{cursor_y} #{cursor_x}")
    tmux("kill-session")
    os.remove(done)
    y, x = map(int, at.split())
    lines = [t.rstrip(" ") for t in text.split("\n")[:rows]]
    # after the last column tmux counts one more
    return lines, (y, min(x, columns - 1))


def by_screen(path, rows, columns):
    with open(path, "rb") as f:
        r = subprocess.run([sys.argv[1], str(rows), str(columns)],
                           stdin=f, capture_output=True, text=True)
    out = r.stdout.split("\n")
    if r.returncode or len(out) < rows + 1:
        return r.stderr, r.returncode
    return out[:rows], tuple(map(int, out[rows].split()))


def main():
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    count = int(sys.argv[3]) if len(sys.argv) > 3 else 200
    env = dict(os.environ, LC_ALL="C.UTF-8", TERM="xterm-256color")
    os.environ.update(env)
    # a session that stays, so that the server does
    tmux("new-session", "-d", "-s", "keep", "sleep 100000")
    tmux("set-option", "-g", "status", "off")
    bad = 0
    with tempfile.TemporaryDirectory() as d:
        for k in range(seed, seed + count):
            rnd = random.Random(k)
            rows, columns = rnd.randint(3, 6), rnd.randint(8, 20)
            parts = [piece(rnd, rows, columns, k % 4 == 0)
                     for _ in range(rnd.randint(1, 25))]
            path = os.path.join(d, "sent")

            def differ(ps):
                with open(path, "w", newline="") as f:
                    f.write("".join(ps))
                a = by_tmux(path, rows, columns)
                b = by_screen(path, rows, columns)
                return None if a == b else (a, b)

            if not differ(parts):
                continue
            bad += 1
            i = 0
            while i < len(parts):
                less = parts[:i] + parts[i + 1:]
                if differ(less):
                    parts = less
                else:
                    i += 1
            a, b = differ(parts)
            print(f"seed {k}, {rows}x{columns}: {parts}")
            print("  tmux  ", a)
            print("  Screen", b)
            if bad == 8:
                break
    tmux("kill-server")
    print(f"check-screen: {bad} differ")
    sys.exit(bad != 0)


main()
