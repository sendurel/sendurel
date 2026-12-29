# std/yaml/scripts/suite.py <folder> > std/yaml/data/suite.json
# Makes data/suite.json from the official YAML test
# suite, one case on a line. <folder> is a checkout
# of the branch `data` of
# https://github.com/yaml/yaml-test-suite, which is
# under the MIT license, data/suite-LICENSE. The
# file was made from the commit
# 6ad3d2c62885d82fc349026c136ef560838fdf3d. Run
# with python3 -I. Only the tests read the file, so
# no program holds it and the package needs no
# NOTICE.
#   id      the name of the case in the suite
#   yaml    the text
#   error   whether the text is not YAML
#   events  what a reader finds, one on a line
#   values  each document as JSON; null when the
#           suite has no JSON for the case
import json
import os
import sys

root = sys.argv[1]
cases = []
for folder, _, files in sorted(os.walk(root)):
    name = os.path.relpath(folder, root).replace(os.sep, "/")
    if "in.yaml" not in files or name.split("/")[0] in ("name", "tags"):
        continue

    def read(f):
        if f not in files:
            return ""
        with open(os.path.join(folder, f), encoding="utf-8", newline="") as h:
            return h.read()

    values = None
    if "in.json" in files:
        values, text = [], read("in.json").strip()
        while text:
            value, end = json.JSONDecoder().raw_decode(text)
            values.append(value)
            text = text[end:].strip()
    cases.append({
        "id": name, "yaml": read("in.yaml"), "error": "error" in files,
        "events": read("test.event"), "values": values})
print("[")
print(",\n".join(json.dumps(c, ensure_ascii=False) for c in cases))
print("]")
