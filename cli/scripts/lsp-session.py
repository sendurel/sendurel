#!/usr/bin/env python3
# cli/scripts/lsp-session.py
# Plays a recorded session to `sndl lsp` and prints
# what the server answers, as text that is the same
# on every machine: a folder is written `$ROOT` or
# `$HOME`, and no time is printed unless `--times`
# asks for them.
#
#   lsp-session.py SNDL SESSION ROOT [--times]
#
# SESSION has one JSON value a line. A line with
# "method" is a message of the editor: with "id" a
# request, whose answer is printed, and without one
# a notification. `{"wait": M}` waits for the
# notification M of the server and prints it. Other
# keys of a line say how to print the answer:
#   "title": T   the line above the answer
#   "first": N   only the N first items, by sortText
#   "count": 1   only whether there are items
#   "brief": 1   only whether there is an answer, and
#                of a list only how long it is
# In a text, `$ROOT` is the folder ROOT, `$HOME` the
# folder of the toolchain, and `$TEXT:<path>` the
# text of a file under ROOT. As a position,
# `$AT:<path>:<text>` is where the text first stands
# in that file, `$AFTER:<path>:<text>` where it ends,
# and `$END:<path>` the end of the file. The
# characters of a line are counted in bytes.
import json, os, queue, subprocess, sys, threading, time


def main():
    tool, session, root = sys.argv[1:4]
    times = "--times" in sys.argv
    root = os.path.realpath(root)
    home = os.path.realpath(os.environ.get("SNDL_HOME", os.getcwd()))

    def place(word, rest):
        path, _, text = rest.partition(":")
        with open(os.path.join(root, path)) as f:
            whole = f.read()
        at = len(whole)
        if word != "$END:":
            at = whole.index(text) + (len(text) if word == "$AFTER:" else 0)
        before = whole[:at]
        line = before.count("\n")
        return {"line": line,
                "character": len(before) - (before.rfind("\n") + 1)}

    def put_in(v):
        if isinstance(v, str):
            if v.startswith("$TEXT:"):
                with open(os.path.join(root, v[6:])) as f:
                    return f.read()
            for word in ("$AT:", "$AFTER:", "$END:"):
                if v.startswith(word):
                    return place(word, v[len(word):])
            return v.replace("$ROOT", root).replace("$HOME", home)
        if isinstance(v, list):
            return [put_in(x) for x in v]
        if isinstance(v, dict):
            return {k: put_in(x) for k, x in v.items()}
        return v

    def take_out(v):
        if isinstance(v, str):
            return v.replace(root, "$ROOT").replace(home, "$HOME")
        if isinstance(v, list):
            return [take_out(x) for x in v]
        if isinstance(v, dict):
            return {k: take_out(x) for k, x in v.items()}
        return v

    p = subprocess.Popen([tool, "lsp"], stdin=subprocess.PIPE,
                         stdout=subprocess.PIPE, cwd=root)
    got = queue.Queue()

    def read():
        f = p.stdout
        while True:
            size = None
            while True:
                line = f.readline()
                if not line:
                    got.put(None)
                    return
                line = line.strip()
                if not line:
                    break
                key, value = line.split(b":", 1)
                if key.lower() == b"content-length":
                    size = int(value)
            got.put(json.loads(f.read(size)))

    threading.Thread(target=read, daemon=True).start()

    def send(m):
        body = json.dumps(m).encode()
        p.stdin.write(b"Content-Length: %d\r\n\r\n" % len(body) + body)
        p.stdin.flush()

    def next_message():
        m = got.get(timeout=300)
        if m is None:
            print("the server ended early")
            sys.exit(1)
        return m

    def show(title, value, ms):
        print("== " + title + (f"  ({ms:.0f} ms)" if times else ""))
        print(json.dumps(take_out(value), indent=1, sort_keys=True,
                         ensure_ascii=False))

    with open(session) as f:
        steps = [json.loads(l) for l in f if l.strip() and l[0] != "#"]
    for step in steps:
        t0 = time.time()
        if "wait" in step:
            while True:
                m = next_message()
                if m.get("method") == step["wait"]:
                    break
            value = m.get("params")
            if "brief" in step:
                value = {"diagnostics": len(value["diagnostics"])}
            show(step.get("title", step["wait"]), value,
                 (time.time() - t0) * 1000)
            continue
        m = {"jsonrpc": "2.0", "method": step["method"]}
        if "params" in step:
            m["params"] = put_in(step["params"])
        if "id" not in step:
            send(m)
            continue
        m["id"] = step["id"]
        send(m)
        while True:
            a = next_message()
            if a.get("id") == step["id"] and "method" not in a:
                break
        value = a.get("result") if "error" not in a else {"error": a["error"]}
        if isinstance(value, dict) and "serverInfo" in value:
            value["serverInfo"]["version"] = "$VERSION"
        if isinstance(value, dict) and "items" in value:
            items = sorted(value["items"], key=lambda i: i["sortText"])
            if "count" in step:
                value = {"items": len(items) > 0}
            else:
                value = items[:step.get("first", len(items))]
        if "brief" in step:
            value = len(value) if isinstance(value, list) \
                else value is not None
        if step.get("title"):
            title = step["title"]
        else:
            title = step["method"]
        show(title, value, (time.time() - t0) * 1000)
    p.stdin.close()
    print("== the server ended with", p.wait(30))


main()
