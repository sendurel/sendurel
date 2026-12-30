"""std/text/scripts/check_characters.py <folder> <file>

Compares <file>, a line for each character with its
code, its category and its folding, with
UnicodeData.txt and CaseFolding.txt in <folder>.
check-unicode.sh runs it.
"""
import os
import sys

NAMES = {
    "Lu": "UppercaseLetter", "Ll": "LowercaseLetter",
    "Lt": "TitlecaseLetter", "Lm": "ModifierLetter",
    "Lo": "OtherLetter", "Mn": "NonspacingMark",
    "Mc": "SpacingMark", "Me": "EnclosingMark",
    "Nd": "DecimalNumber", "Nl": "LetterNumber",
    "No": "OtherNumber", "Pc": "ConnectorPunctuation",
    "Pd": "DashPunctuation", "Ps": "OpenPunctuation",
    "Pe": "ClosePunctuation", "Pi": "InitialPunctuation",
    "Pf": "FinalPunctuation", "Po": "OtherPunctuation",
    "Sm": "MathSymbol", "Sc": "CurrencySymbol",
    "Sk": "ModifierSymbol", "So": "OtherSymbol",
    "Zs": "SpaceSeparator", "Zl": "LineSeparator",
    "Zp": "ParagraphSeparator", "Cc": "Control",
    "Cf": "Format", "Cs": "Surrogate", "Co": "PrivateUse",
}


def main(folder, printed):
    category, folding, first = {}, {}, 0
    with open(os.path.join(folder, "UnicodeData.txt")) as f:
        for line in f:
            p = line.split(";")
            c = int(p[0], 16)
            if p[1].endswith("First>"):
                first = c
                continue
            for x in range(first if p[1].endswith("Last>") else c, c + 1):
                category[x] = NAMES[p[2]]
    with open(os.path.join(folder, "CaseFolding.txt"),
              encoding="utf-8") as f:
        for line in f:
            p = [x.strip() for x in line.split("#")[0].split(";")]
            if len(p) > 2 and p[1] in "CF":
                folding[int(p[0], 16)] = [int(x, 16) for x in p[2].split()]
    count = wrong = 0
    with open(printed) as f:
        for line in f:
            p = line.split()
            c = int(p[0])
            count += 1
            if (p[1] != category.get(c, "Unassigned")
                    or [int(x) for x in p[2:]] != folding.get(c, [c])):
                wrong += 1
                if wrong < 6:
                    print("wrong: " + line.strip())
    print("%d characters, %d wrong" % (count, wrong))
    return 1 if wrong or count != 0x110000 - 2048 else 0


sys.exit(main(*sys.argv[1:]))
