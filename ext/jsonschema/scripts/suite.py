# ext/jsonschema/scripts/suite.py <folder> > ext/jsonschema/data/suite.json
# Makes data/suite.json from the official JSON Schema
# test suite, one case on a line: what holds for draft
# 7, 2019-09 or 2020-12. <folder> is a checkout of
# https://github.com/json-schema-org/JSON-Schema-Test-Suite,
# which is under the MIT license, data/suite-LICENSE.
# The file was made from the commit
# 5010d028b8ad1ae1cce4ee85e495730cd38f374a. Run with
# python3 -I.
#   id       the file and the description
#   drafts   the drafts that it holds for
#   schema   the schema
#   others   further schemas by their id
#   formats  whether formats are checked
#   tests    pairs of a value and whether it fits, with
#            a description
import json
import os
import sys

VERSIONS = (7, 2019, 2020)


def fits(text, version):
    good = True
    for one in (text or "").split(","):
        if not one:
            continue
        number = int(one.lstrip("<="))
        if one.startswith("<="):
            good = version <= number
        elif one.startswith("="):
            good = version == number
        else:
            good = version >= number
        if version <= number:
            break
    return good


root = os.path.join(sys.argv[1], "validation", "tests")
out = []
for folder in ("", "optional"):
    top = os.path.join(root, folder)
    for name in sorted(os.listdir(top)):
        if not name.endswith(".json"):
            continue
        with open(os.path.join(top, name), encoding="utf-8") as h:
            cases = json.load(h)["tests"]
        for c in cases:
            drafts = [v for v in VERSIONS
                      if fits(c.get("compatibility"), v)]
            if not drafts:
                continue
            tags = c.get("tags", [])
            out.append({
                "id": (folder + "/" if folder else "")
                + name[:-5] + ": " + c["description"],
                "drafts": drafts,
                "schema": c["schema"],
                "others": c.get("externalSchemas", {}),
                "formats": "format-assertion" in tags,
                "tests": [[t["data"], t["valid"], t["description"]]
                          for t in c["tests"]]})
print("[")
print(",\n".join(json.dumps(c, ensure_ascii=False) for c in out))
print("]")
