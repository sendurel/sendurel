#!/usr/bin/env python3
"""Turns British spellings into American ones.

    python3 tools/spelling/american.py            # count, change nothing
    python3 tools/spelling/american.py --list     # and name every place
    python3 tools/spelling/american.py --apply    # rewrite files and names

It works on the files git tracks under the folder it is run from, so it can be
run again on any later tree. A word is changed only if it is in the table
below; the count also names words that look British and are not in it.

A shorter word can change how `sndl fmt` breaks a line, so run tools/ci/fmt.sh
afterwards and format what it newly names. Then run the test suite and the
compiler's check-outcomes.sh.

Left alone: design/ (records of what was said and why), vendor/, licence and
notice texts, data folders, kept outcomes (the check scripts write them anew),
quoted lines, web addresses, the title of a link to another site, and any line
that says `spelling: keep`.
"""
import collections
import os
import re
import subprocess
import sys

# British stem, American stem, the endings the stem takes.
S = "- s"
VERB = "- s d r rs"
ISE = "e es ed er ers ing ation ations able"
STEMS = """
colour color - s ed ing ful less
behaviour behavior - s al
neighbour neighbor - s ing hood
favour favor - s ed ing ite ites able
honour honor - s ed ing
harbour harbor - s ed ing
flavour flavor - s ed
humour humor -
labour labor - s
rumour rumor - s
armour armor - ed
vapour vapor -
endeavour endeavor - s
rigour rigor -
licence license - s d
defence defense - s
offence offense - s
pretence pretense -
catalogue catalog - s d
dialogue dialog - s
analogue analog - s
grey gray - s ed ing er est scale
artefact artifact - s
programme program - s
judgement judgment - s al
acknowledgement acknowledgment - s
ageing aging -
centre center - s
centred centered -
metre meter - s
millimetre millimeter - s
centimetre centimeter - s
kilometre kilometer - s
litre liter - s
fibre fiber - s
theatre theater - s
lustre luster -
meagre meager -
whilst while -
amongst among -
learnt learned -
spelt spelled -
misspelt misspelled -
chequered checkered -
cancell cancel ed ing er
labell label ed ing
modell model ed ing er
travell travel ed ing er ers
signall signal ed ing er
totall total ed ing
levell level ed ing
fulfil fulfill - s ment
enrol enroll - s ment
analys analyz e ed ing er ers
paralys paralyz e ed es ing
"""
# Verbs in -ise, without the "ise": each takes the endings of ISE.
ISE_VERBS = """
amort apolog author capital categor character custom digit emphas
equal factor final focal formal general global harmon initial internation
international item lexical linear local material maxim mechan memo minim modular
monomorph neutral normal notar optim organ parallel paramet parametr
parenthes penal polar priorit random rational real recogn reorgan
sanit serial deserial special stabil standard summar symbol synchron
synthes token uninitial unrecogn util vector virtual visual
"""


def table():
    words = {}
    for line in STEMS.split("\n"):
        if not line:
            continue
        british, american, *ends = line.split()
        for end in ends:
            end = "" if end == "-" else end
            words[british + end] = american + end
    for stem in ISE_VERBS.split():
        for end in ISE.split():
            words[stem + "is" + end] = stem + "iz" + end
    return words


WORDS = table()

# Words that end like British ones and are right as they are.
FINE = re.compile(
    r"(advertis|advis|aris|bois|bruis|chemis|clockwis|compris|compromis|concis|"
    r"cruis|demis|despis|devis|disguis|enterpris|excis|exercis|expertis|"
    r"franchis|improvis|incis|lengthwis|likewis|nois|otherwis|paradis|"
    r"pairwis|piecewis|pointwis|bitwis|elementwis|rowwis|stepwis|premis|"
    r"precis|prais|promis|rais|revis|rise|supervis|surpris|televis|"
    r"tortois|turquois|wise|poise|cisel|glis|adis|vdis|madvis|fadvis|"
    r"programmer|treatis|repris|appris|mortis|reris|guise|anis|louis|"
    r"denis|paris|isis|crisis|basis|axis|oasis|this|analysis)", re.I)
SUSPECT = re.compile(
    r"\w{3,}(is(e|es|ed|er|ers|ing|ation|ations|able)|our|ours)$")
OUR = set("hour our your four pour tour flour sour detour contour devour "
          "scour velour troubadour paramour glamour outpour downpour".split())

# Places where a word is data: what others write, or a text a test compares.
STRING = r'''"(?:\\.|[^"\\])*"'''
KEEP_IN = [
    # A package may name its file LICENCE.
    (r"^compiler/build/src/build/notices\.sndl$", r'"licence"|`LICENCE`'),
    (r"^compiler/build/tests/build\.sndl$", r'"licence\.txt"'),
    # The two spellings are what the diff test tells apart.
    (r"^ext/diff/.*test.*\.sndl$", STRING),
    # CSS has both spellings of the color.
    (r"^ext/(color|svg)/.*\.sndl$", r'"grey"'),
    # What the Python package colour-science is called in code.
    (r"^ext/color/scripts/", r"\bcolour\b"),
    # The names of the cases in ext/image/data.
    (r"^ext/image/(tests|scripts)/", STRING),
]
SKIP = re.compile(
    r"(^|/)(vendor|design|outcomes|spelling|ports)/"
    r"|(^|/)data/(?!.*\.sndl$)"
    r"|^compiler/speed/data/"
    r"|(^|/)(LICEN[CS]E|NOTICE|COPYING|COPYRIGHT)[^/]*$"
    r"|\.tsv$")
# Also what GitHub Actions calls its own `cancelled()`, and LICENCE in
# capitals, which is always the name of a file; a Python package; a time zone.
PROTECT = re.compile(
    r"\[[^\]]*\]\(https?://[^)]*\)|https?://[^\s)>\"'`]+"
    r"|cancelled\(\)|\bLICENCE\b|colour-science|Coral_Harbour")
# A word, or a part of a camelCase or snake_case name. A letter after a
# backslash is an escape, not the start of a word.
TOKEN = re.compile(r"(?<=\\[nrt])[a-z]+|(?<!\\)(?:[A-Z]?[a-z]+|[A-Z]+(?![a-z]))")


def cased(like, word):
    if like.isupper() and len(like) > 1:
        return word.upper()
    if like[0].isupper():
        return word[0].upper() + word[1:]
    return word


def suspect(word):
    return (SUSPECT.search(word) and word not in OUR and not FINE.search(word)
            and not word.endswith(("hour", "four", "tour", "pour")))


def rewrite(path, line, found, unknown):
    if "spelling: keep" in line:
        return line
    if path.endswith(".md") and line.lstrip().startswith(">"):
        return line
    spans = [m.span() for m in PROTECT.finditer(line)]
    for where, what in KEEP_IN:
        if re.search(where, path):
            spans += [m.span() for m in re.finditer(what, line)]

    def one(m):
        if any(a <= m.start() < b for a, b in spans):
            return m.group()
        low = m.group().lower()
        if low not in WORDS:
            if suspect(low):
                unknown[low] += 1
            return m.group()
        found.append((m.start(), m.group()))
        return cased(m.group(), WORDS[low])

    return TOKEN.sub(one, line)


def kind(path, line, at):
    if path.startswith("design/"):
        return "design pages"
    if path.endswith(".md"):
        return "published pages"
    if path.endswith((".sndl", ".c", ".h", ".py", ".sh", ".toml")):
        mark = "//" if path.endswith((".sndl", ".c", ".h")) else "#"
        strings = [m.span() for m in re.finditer(r'"(?:\\.|[^"\\])*"', line)]
        inside = any(a <= at < b for a, b in strings)
        comment = line.find(mark)
        while comment >= 0 and any(a <= comment < b for a, b in strings):
            comment = line.find(mark, comment + 1)
        if 0 <= comment <= at:
            return "comments"
        test = "/tests/" in "/" + path or ".test." in path
        if inside:
            return "strings in tests" if test else "messages and other strings"
        return "names in tests" if test else "names in code"
    return "other files"


def main():
    apply = "--apply" in sys.argv
    show = "--list" in sys.argv
    design = "--design" in sys.argv  # count design/ too; never with --apply
    files = subprocess.check_output(["git", "ls-files", "-z"], text=True)
    files = [f for f in files.split("\0") if f]
    counts = collections.Counter()
    words = collections.Counter()
    unknown = collections.Counter()
    changed, renames = 0, []
    for path in files:
        skip = SKIP.search(path)
        if skip and not (design and not apply and path.startswith("design/")):
            continue
        if os.path.islink(path):
            continue
        try:
            with open(path, encoding="utf-8", newline="") as f:
                text = f.read()
        except (UnicodeDecodeError, FileNotFoundError):
            continue
        out = []
        for number, line in enumerate(text.split("\n"), 1):
            found = []
            out.append(rewrite(path, line, found, unknown))
            for at, word in found:
                counts[kind(path, line, at)] += 1
                words[word.lower()] += 1
                if show:
                    print(f"{path}:{number}: {word} [{kind(path, line, at)}]")
        new = "\n".join(out)
        name = rewrite("", path, [], collections.Counter())
        if name != path and not skip:
            renames.append((path, name))
        if new != text:
            changed += 1
            if apply:
                with open(path, "w", encoding="utf-8", newline="") as f:
                    f.write(new)
    for old, new in renames:
        print(("renamed " if apply else "would rename ") + f"{old} -> {new}")
        if apply:
            os.makedirs(os.path.dirname(new) or ".", exist_ok=True)
            subprocess.check_call(["git", "mv", old, new])
    print(f"{sum(counts.values())} words in {changed} files")
    for k, n in counts.most_common():
        print(f"  {n:5}  {k}")
    print("by word:", ", ".join(f"{w} {n}" for w, n in words.most_common(15)))
    if unknown:
        print("not in the table, look at these:",
              ", ".join(f"{w} {n}" for w, n in unknown.most_common()))


if __name__ == "__main__":
    main()
