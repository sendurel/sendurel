#!/usr/bin/env python3
"""std/terminal/scripts/check-pty.py <program>

Runs tools/keys.sndl, built as <program>, on a
terminal that this script makes, and checks what no
test block can: the modes of the terminal while the
program runs and after each way it ends, keys, the
size of the window, and lines that are not shown.

  sndl build -o out/keys std/terminal/tools/keys.sndl
  python3 std/terminal/scripts/check-pty.py out/keys

Linux and macOS. RUNNER names an emulator.
"""
import fcntl
import os
import pty
import select
import shlex
import signal
import struct
import subprocess
import sys
import termios
import time

BAD = 0


def check(name, ok, seen=""):
    global BAD
    print("pass  " if ok else "FAIL  ", name, "" if ok else repr(seen)[-900:])
    BAD += not ok


class Run:
    def __init__(self, *args, env=None, rows=30, columns=100):
        self.master, self.slave = pty.openpty()
        self.resize(rows, columns)
        self.before = termios.tcgetattr(self.slave)
        full = {k: v for k, v in os.environ.items()
                if k not in ("NO_COLOR", "COLORTERM", "WT_SESSION",
                             "TERM_FEATURES", "TERM_PROGRAM",
                             "ConEmuANSI")}
        full.update({"TERM": "xterm-256color"}, **(env or {}))
        self.out = b""
        cmd = shlex.split(os.environ.get("RUNNER", ""))
        self.p = subprocess.Popen(
            cmd + [sys.argv[1], *args], stdin=self.slave,
            stdout=self.slave, stderr=self.slave, env=full,
            start_new_session=True,
            preexec_fn=lambda: fcntl.ioctl(0, termios.TIOCSCTTY, 0))

    def resize(self, rows, columns):
        fcntl.ioctl(self.master, termios.TIOCSWINSZ,
                    struct.pack("HHHH", rows, columns, 0, 0))

    def wait(self, text, limit=20):
        end = time.time() + limit
        while text not in self.out and time.time() < end:
            if select.select([self.master], [], [], 0.1)[0]:
                self.out += os.read(self.master, 65536)
        return text in self.out

    def send(self, data):
        os.write(self.master, data)

    def modes(self):
        return termios.tcgetattr(self.slave)

    def end(self):
        try:
            code = self.p.wait(20)
        except subprocess.TimeoutExpired:
            self.p.kill()
            code = "no end"
        while select.select([self.master], [], [], 0.2)[0]:
            self.out += os.read(self.master, 65536)
        return code


def ends(name, r, code):
    got = r.end()
    check(f"{name}: the exit code is {code}", got == code, (got, r.out))
    check(f"{name}: the modes are as before", r.modes() == r.before)
    check(f"{name}: the screen is given back",
          b"\x1b[?25h" in r.out and b"\x1b[?1049l" in r.out, r.out)


r = Run("keys")
check("it starts", r.wait(b"ready"), r.out)
local = r.modes()[3]
check("keys are not shown and not held",
      not local & (termios.ECHO | termios.ICANON))
check("Ctrl+C still ends the program", local & termios.ISIG)
for sent, want in [
    (b"x", b"Press(key: Typed(c: 'x')"),
    ("ű".encode(), "Typed(c: 'ű')".encode()),
    (b"\x1b[1;5A", b"Press(key: Up, mods: Mods(shift: false, "
                   b"alt: false, ctrl: true))"),
    (b"\x1b", b"Press(key: Escape"),
    (b"\x1a", b"Typed(c: 'z')"),
    (b"\x1b[<0;3;2M", b"Mouse(act: Pressed(button: LeftButton)"),
    (b"\x1b[200~two\rlines\x1b[201~", b"Paste(text:"),
]:
    r.send(sent)
    check(f"reads {sent!r}", r.wait(want), r.out[-300:])
# a code in two parts, a moment apart
r.send(b"\x1b[")
time.sleep(0.01)
r.send(b"B")
check("reads a code in two parts", r.wait(b"Press(key: Down"), r.out[-300:])
# a paste in parts, its end cut at each place
for cut in range(7):
    r.out = b""
    end = b"\x1b[201~"
    for part in (b"\x1b[200~part %d " % cut, b"\x1b[20", end[:cut],
                 end[cut:]):
        r.send(part)
        time.sleep(0.01)
    check(f"reads a paste in parts, cut at {cut}",
          r.wait(b"Paste(text: \"part %d " % cut), r.out[-300:])
r.resize(40, 120)
check("tells a new size",
      r.wait(b"Resized(size: Size(rows: 40, columns: 120))"), r.out[-300:])
r.send(b"c")
check("asks where the cursor is", r.wait(b"\x1b[6n"), r.out[-300:])
r.send(b"y\x1b[7;")
time.sleep(0.3)
r.send(b"9Rz")
check("reads where the cursor is", r.wait(b" at 6,8"), r.out[-300:])
check("keeps the keys around it", r.wait(b"Typed(c: 'y')")
      and r.wait(b"Typed(c: 'z')"), r.out[-300:])
for sent, want in [
    (b"\x1b]11;rgb:ffff/8080/0000\x1b\\", b"on Rgb(r: 255, g: 128, b: 0)"),
    (b"\x1b]11;rgb:28/2a/36\x07", b"on Rgb(r: 40, g: 42, b: 54)"),
    (b"", b"on Inherit"),
]:
    r.out = b""
    r.send(b"g")
    r.wait(b"\x1b]11;?\x1b\\\x1b[6n")
    r.send(sent + b"\x1b[1;1R")
    check(f"the background {sent!r}", r.wait(want), r.out[-300:])
r.send(b"n")
r.wait(b" sent")
check("bell, notification, clipboard, cursor",
      b"\x07\x1b]9;done\x07\x1b]52;c;aGVsbG8=\x07\x1b[6 q" in r.out,
      r.out[-300:])
r.send(b"q")
ends("a normal end", r, 0)
check("the cursor has its own shape again", b"\x1b[0 q" in r.out)

r = Run("keys")
r.wait(b"ready")
r.send(b"\x03")
ends("Ctrl+C", r, 130)

r = Run("keys")
r.wait(b"ready")
r.p.send_signal(signal.SIGTERM)
ends("a terminate signal", r, 143)

r = Run("keys")
r.wait(b"ready")
r.send(b"b")
ends("a bug", r, 101)
check("a bug: its message is on the first screen",
      r.out.rfind(b"asked for") > r.out.rfind(b"\x1b[?1049l"), r.out)

r = Run("all")
r.wait(b"ready")
r.send(b"\x03")
check("Ctrl+C as a key", r.wait(b"Typed(c: 'c')"), r.out)
r.send(b"q")
ends("with Ctrl+C as a key", r, 0)

r = Run("exact")
r.wait(b"ready")
check("asks for exact keys", b"\x1b[?1049h" in r.out.split(b"\x1b[>5u")[0]
      and b"\x1b[>5u" in r.out, r.out)
for sent, want in [
    (b"\x1b[105;5u", b"Typed(c: 'i'), mods: Mods(shift: false, "
                     b"alt: false, ctrl: true)"),
    (b"\t", b"Press(key: Tab"),
]:
    r.send(sent)
    check(f"exact keys: {sent!r}", r.wait(want), r.out[-300:])
r.send(b"\x1b[99;5u")
ends("Ctrl+C with exact keys", r, 130)
check("exact keys: turned off on the screen that had them",
      b"\x1b[<u" in r.out.split(b"\x1b[?1049l")[0], r.out)

r = Run("allexact")
r.wait(b"ready")
r.send(b"\x1b[99;5u")
check("Ctrl+C as an exact key", r.wait(b"Typed(c: 'c')"), r.out)
r.send(b"q")
ends("with Ctrl+C as an exact key", r, 0)

ASK = b"\x1b[16t\x1b[c\x1b[6n"
for name, env, answer, want in [
    ("pixels", {}, b"\x1b_Gi=31;OK\x1b\\\x1b[6;16;8t\x1b[?62;4c",
     b"\x1b_Ga=T,f=32,q=2,C=1,s=300,v=200,c=40,r=13,m=1;"),
    ("sixels", {}, b"\x1b[6;16;8t\x1b[?62;4c",
     b"\x1bP0;1;0q\"1;1;320;204#0;2;"),
    ("blocks", {}, b"\x1b[?62;22c", "\u2580".encode()),
    ("an error", {}, b"\x1b_Gi=31;EINVAL:no\x1b\\\x1b[?62c",
     "\u2580".encode()),
    ("no question", {"TERM": "linux"}, None, "\u2580".encode()),
]:
    r = Run("picture", env=env)
    if answer is not None:
        check(f"a picture, {name}: asks", r.wait(ASK), r.out)
        r.send(answer + b"\x1b[1;1R")
    check(f"a picture, {name}", r.wait(want), r.out[:300])
    check(f"a picture, {name}: its size", r.wait(b"\x1b[21;46H"), r.out[-300:])
    check(f"a picture, {name}: asks once",
          r.out.count(ASK) == (answer is not None), r.out.count(ASK))
    r.send(b"q")
    ends(f"a picture, {name}", r, 0)

r = Run("scroll")
r.wait(b"!")
check("a part of the screen scrolls",
      b"\x1b7\x1b[0m\x1b[3;8r\x1b[3S\x1b[r\x1b8!" in r.out, r.out)
r.send(b"q")
ends("scrolling", r, 0)

r = Run("history")
r.wait(b"!")
check("clears the rows below",
      b"\x1b[4;5H\x1b[0m\x1b[J!" in r.out, r.out[-300:])
r.send(b"x")
check("clears what is above", r.wait(b"\x1b[3J"), r.out[-300:])
r.send(b"x")
check("without a screen of its own: the exit code is 0",
      r.end() == 0 and b"\x1b[?1049" not in r.out, r.out[-300:])

r = Run("mark")
r.wait(b"133;B\x07")
r.send(b"x\n")
r.end()
check("marks", r.out == b"\x1b]133;A\x07$ \x1b]133;B\x07x\r\n"
      b"\x1b]133;C\x07done\r\n\x1b]133;D;3\x07", r.out)

r = Run("line", env={"COLORTERM": "truecolor"})
r.end()
check("a wavy line", r.out == b"\x1b[0;4m\x1b[4:3m\x1b[58:5:1mwavy\x1b[0m "
      b"\x1b[0;4m\x1b[4:4mdotted\x1b[0m\r\n", r.out)

for env, want in [
    ({}, b"\x1b[0;31mred\x1b[0m \x1b[0;1mbold\x1b[0m "
         b"\x1b[0;38;5;208morange\x1b[0m\r\n30x100"),
    ({"COLORTERM": "truecolor"}, b"\x1b[0;38;2;255;136;0morange"),
    ({"NO_COLOR": "1"}, b"red \x1b[0;1mbold\x1b[0m orange"),
    ({"TERM": "dumb"}, b"red bold orange"),
]:
    r = Run("print", env=env)
    r.end()
    check(f"colors with {env}", want in r.out, r.out)

r = Run("race")
r.wait(b"ready")
for c in (b"x", b"y", b"z"):
    time.sleep(0.4)
    r.send(c)
    check(f"two tasks wait for keys: {c!r}",
          r.wait(b"got Press(key: Typed(c: '" + c + b"')"), r.out[-300:])
check("two tasks: the exit code is 0", r.end() == 0)

r = Run("impatient")
r.wait(b"ready")
r.send(b"\x1b")
check("Escape for a caller that stops the wait again and again",
      r.wait(b"got Press(key: Escape", 3), r.out[-300:])
r.send(b"\x1b[")
time.sleep(0.02)
r.send(b"B")
check("a code in two parts for such a caller",
      r.wait(b"got Press(key: Down", 3), r.out[-300:])
r.send(b"q")
check("such a caller: the exit code is 0", r.end() == 0)

r = Run("late")
r.wait(b"0: late")
r.send(b"ha")
r.wait(b"2: late")
r.send(b"lf\n")
check("a line that waits ended by a timeout", r.wait(b"last: half"), r.out)
r.end()

r = Run("latekeys")
r.wait(b"ready")
r.send(b"x")
check("keys after such a wait", r.wait(b"Typed(c: 'x')"), r.out)
r.send(b"q")
r.end()

for env, want in [
    ({"WT_SESSION": "1"}, True), ({"TERM_FEATURES": "T3PSc7"}, True),
    ({"TERM_FEATURES": "T3Pq"}, False), ({}, False),
]:
    r = Run("progress", env=env)
    r.end()
    code = (b"\x1b]9;4;3;0\x07\x1b]9;4;1;40\x07"
            b"\x1b]9;4;1;100\x07\x1b]9;4;0;0\x07")
    check(f"progress with {env}", r.out == (code if want else b""), r.out)

r = Run("link")
r.end()
check("a link", b"\x1b]8;;https://a.b\x1b\\docs\x1b]8;;\x1b\\" in r.out,
      r.out)

r = Run("hidden")
r.wait(b"Password: ")
r.send(b"secret\n")
r.wait(b"got secret")
r.send(b"open\n")
code = r.end()
check("a hidden line", code == 0 and r.out.count(b"secret") == 1
      and r.out.count(b"open") == 2 and b"then open" in r.out, r.out)
check("a hidden line: the modes are as before", r.modes() == r.before)

print("check-pty:", "ok" if not BAD else f"{BAD} failed")
sys.exit(BAD != 0)
