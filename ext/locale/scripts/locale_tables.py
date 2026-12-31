#!/usr/bin/env python3
"""ext/locale/scripts/locale_tables.py <folder>

Writes the data of ext/locale from the folder that
fetch-cldr.sh fills:
  data/languages/<xx>.txt   one file a language
  src/locale/languages/languages.sndl
  src/locale/tables.sndl    what is not of one
                            language
Run from the root. `sorting_tables.py` writes
data/sorting/, which must be there first.

A file of a language has a part for the language
itself, then one for each variant after a line such
as `=GB` or `=Latn-BA`. A part of a variant has only
the lines that differ. A line is a key and its
fields, with tabs between:
  n   numbers: the ten digits, decimal, group,
      minus, percent, infinity, not a number, the
      fewest digits before a group, and the patterns
      for numbers, percent, money and accounts, then
      the decimal and the group of money if other
  N   the same with the digits 0 to 9, where `n`
      has others
  M m K k   months: in a date, short, alone, alone
            and short
  D d E e   weekdays from Monday, the same four
  a   the halves of the day
  B   parts of the day: `6:morning` for each
  G   before and after the year 1
  f   dates: full, long, medium, short
  t   times: the same four
  j   date and time together: the same four, then
      with a word such as `at` between
  z   an offset: with its hours, its text, and UTC
  l   lists: start, middle, end, two; for and, or
      and units
  s   scripts by region, as `Hant:HK,MO,TW`
  p P   rules of the plural, and of the ordinals
  o   the region and the script that the language
      alone stands for
  c C   short numbers, and long ones: `3:0 ezer` for
      1000 and up, `3:one:` where a case has a
      pattern of its own
  rs rm rh rd rw ro rq ry   times from now, from
      seconds to years: a word such as `-1=tegnap`,
      and `+` or `-`, the case and the pattern
  HUF   a currency: symbol, narrow symbol, and
      its own decimal and group signs if it has them
data/names/<xx>.txt has names of languages, scripts
and regions by code, in the same parts, and
  Europe/Vienna   a time zone: its city, and the three
      names below where it has ones of its own
  @Europe_Central   a group of zones with one time: its
      name, the one in winter and the one in summer
  @   the same three for a zone in no group, with `{0}`
      for its city
  ()  a name with others in parentheses, and what is
      between those
"""
import json
import pathlib
import re
import sys

root = pathlib.Path(sys.argv[1])
package = pathlib.Path("ext/locale")
WIDTHS = ["full", "long", "medium", "short"]
FIELDS = {"s": "second", "m": "minute", "h": "hour", "d": "day",
          "w": "week", "o": "month", "q": "quarter", "y": "year"}
WEEK = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]


def load(path):
    return json.loads((root / path).read_text(encoding="utf-8"))


def supplemental(name):
    return load(f"core/supplemental/{name}.json")["supplemental"]


digits = {k: v["_digits"] for k, v
          in supplemental("numberingSystems")["numberingSystems"].items()
          if v["_type"] == "numeric"}
cardinals = supplemental("plurals")["plurals-type-cardinal"]
ordinals = supplemental("ordinals")["plurals-type-ordinal"]
periods = supplemental("dayPeriods")["dayPeriodRuleSet"]
likely = supplemental("likelySubtags")["likelySubtags"]


def script_of(tag):
    return likely[tag].split("-")[1]


def names(table, keys):
    return [table[k] for k in keys]


def numbers(n, system):
    s = n[f"symbols-numberSystem-{system}"]
    money = n[f"currencyFormats-numberSystem-{system}"]
    return [
        digits[system], s["decimal"], s["group"], s["minusSign"],
        s["percentSign"], s["infinity"], s["nan"],
        n["minimumGroupingDigits"],
        n[f"decimalFormats-numberSystem-{system}"]["standard"],
        n[f"percentFormats-numberSystem-{system}"]["standard"],
        money["standard"], money["accounting"],
        s.get("currencyDecimal", ""), s.get("currencyGroup", "")]


# the parts of a date that have a pattern of their
# own, long, medium and short
PARTS = ("yMMMM", "yMMM", "yM", "MMMMd", "MMMd", "Md",
         "MMMMEd", "MMMEd", "MEd", "y")


def part_pattern(found, skeleton):
    """The pattern of a skeleton. A long one has the
    names written out. CLDR has few of those, so it is
    made from the medium one where there is none, as
    CLDR's rule for skeletons has it."""
    if "MMMM" not in skeleton:
        return found[skeleton]
    pattern = found.get(skeleton) or found[skeleton.replace("MMMM", "MMM")]
    out = []
    for m in re.finditer(r"('[^']*')|([a-zA-Z])\2*|[^a-zA-Z']+", pattern):
        quoted, run = m[1], m[0]
        if not quoted and run[0] in "ML" and len(run) == 3:
            run = run[0] * 4
        elif not quoted and run[0] in "Ec" and len(run) <= 3:
            run = run[0] * 4
        out.append(run)
    return "".join(out)


def parts_of_day(language, day):
    rules = periods.get(language, {})
    found = []
    for name, rule in rules.items():
        if "_from" in rule:
            found.append((int(rule["_from"][:2]), day[name]))
    return [f"{hour}:{name}" for hour, name in sorted(found)]


def rules_of(table, language):
    rules = table.get(language)
    if rules is None:
        return []
    out = []
    for key, text in rules.items():
        case = key.removeprefix("pluralRule-count-")
        rule = text.split("@")[0].strip()
        if case != "other":
            out.append(f"{case}:{rule}")
    return out


def read(tag):
    lines = {}
    language = tag.split("-")[0]

    def main(package_name, file):
        whole = load(f"{package_name}/main/{tag}/{file}.json")
        return whole["main"][tag]

    n = main("numbers-full", "numbers")["numbers"]
    system = n["defaultNumberingSystem"]
    lines["n"] = numbers(n, system)
    lines["N"] = [] if system == "latn" else numbers(n, "latn")
    dates = main("dates-full", "ca-gregorian")["dates"]
    c = dates["calendars"]["gregorian"]
    months = [str(i) for i in range(1, 13)]
    for keys, order, kind in ["MmKk", months, "months"], ["DdEe", WEEK, "days"]:
        both = [names(c[kind][use][width], order)
                for use in ("format", "stand-alone")
                for width in ("wide", "abbreviated")]
        lines[keys[0]] = both[0]
        lines[keys[1]] = both[1]
        lines[keys[2]] = both[2] if both[2] != both[0] else []
        lines[keys[3]] = both[3] if both[3] != both[1] else []
    day = c["dayPeriods"]["format"]["abbreviated"]
    lines["a"] = [day["am"], day["pm"]]
    lines["G"] = [c["eras"]["eraAbbr"]["0"], c["eras"]["eraAbbr"]["1"]]
    lines["f"] = names(c["dateFormats"], WIDTHS)
    lines["t"] = names(c["timeFormats"], WIDTHS)
    plain = re.sub("'[^']*'", "", "".join(lines["t"]))
    lines["B"] = parts_of_day(language, day) if "B" in plain else []
    available = c["dateTimeFormats"]["availableFormats"]
    lines["g"] = [part_pattern(available, k) for k in PARTS]
    lines["j"] = names(c["dateTimeFormats"], WIDTHS) + names(
        c["dateTimeFormats-atTime"]["standard"], WIDTHS)
    z = main("dates-full", "timeZoneNames")["dates"]["timeZoneNames"]
    lines["z"] = [z["hourFormat"], z["gmtFormat"],
                  z.get("gmtZeroFormat", z["gmtFormat"].replace("{0}", "").strip())]
    lists = main("misc-full", "listPatterns")["listPatterns"]
    lines["l"] = [lists[f"listPattern-type-{kind}"][place]
                  for kind in ("standard", "or", "unit")
                  for place in ("start", "middle", "end", "2")]
    d = n[f"decimalFormats-numberSystem-{system}"]
    lines["c"] = compact(d["short"]["decimalFormat"])
    lines["C"] = compact(d["long"]["decimalFormat"])
    fields = main("dates-full", "dateFields")["dates"]["fields"]
    for key, name in FIELDS.items():
        lines["r" + key] = from_now(fields[name])
    lines["p"] = rules_of(cardinals, tag) or rules_of(cardinals, language)
    lines["P"] = rules_of(ordinals, tag) or rules_of(ordinals, language)
    for code, m in main("numbers-full", "currencies")["numbers"]["currencies"].items():
        symbol = m.get("symbol", code)
        narrow = m.get("symbol-alt-narrow", symbol)
        line = [] if (symbol, narrow) == (code, code) else [symbol, narrow]
        if "decimal" in m or "group" in m:
            line = [symbol, narrow, m.get("decimal", ""), m.get("group", "")]
        lines[code] = line
    return lines


def compact(forms):
    """`3:0K`, and `3:one:0 E` where the case differs."""
    by_size = {}
    for key, pattern in forms.items():
        m = re.fullmatch("(10+)-count-(.*)", key)
        if m:
            by_size.setdefault(len(m[1]) - 1, {})[m[2]] = pattern
    out = []
    for size, cases in sorted(by_size.items()):
        other = cases.get("other")
        if other is None:
            assert len(cases) == 1, cases
            other = next(iter(cases.values()))
        out.append(f"{size}:{other}")
        out += [f"{size}:{c}:{p}" for c, p in cases.items() if p != other]
    return out


def from_now(field):
    out = [f"{k.removeprefix('relative-type-')}={v}"
           for k, v in field.items() if k.startswith("relative-type-")]
    for sign, way in ("+", "future"), ("-", "past"):
        cases = {k.removeprefix("relativeTimePattern-count-"): v
                 for k, v in field[f"relativeTime-type-{way}"].items()}
        other = cases["other"]
        out.append(f"{sign}other:{other}")
        out += [f"{sign}{c}:{p}" for c, p in cases.items() if p != other]
    return out


def three(long):
    return [long.get(t, "") for t in ("generic", "standard", "daylight")]


def cities(path, zones):
    for name, zone in zones.items():
        if "_type" in zone:
            yield path + name, zone.get("exemplarCity"), zone.get("long")
        else:
            yield from cities(path + name + "/", zone)


def groups(path, zones):
    """The group that each zone is in now, if any."""
    for name, zone in zones.items():
        if isinstance(zone, dict):
            yield from groups(path + name + "/", zone)
            continue
        last = zone[-1]["usesMetazone"]
        if "_to" not in last:
            zone_groups.setdefault(last["_mzone"], []).append(path + name)


zone_groups = {}
groups_of = supplemental("metaZones")["metaZones"]["metazoneInfo"]["timezone"]
for _ in groups("", groups_of):
    pass


def names_of(tag):
    def main(file, key):
        whole = load(f"localenames-full/main/{tag}/{file}.json")
        return whole["main"][tag]["localeDisplayNames"][key]
    found = {}
    for file in "languages", "scripts", "territories":
        for code, name in main(file, file).items():
            if "-alt-" not in code and name != code:
                found[code] = [name]
    pattern = load(f"localenames-full/main/{tag}/localeDisplayNames.json")
    pattern = pattern["main"][tag]["localeDisplayNames"]["localeDisplayPattern"]
    zones = load(f"dates-full/main/{tag}/timeZoneNames.json")
    zones = zones["main"][tag]["dates"]["timeZoneNames"]
    found["@"] = [zones["regionFormat"]] + [
        zones[f"regionFormat-type-{t}"] for t in ("standard", "daylight")]
    for zone, city, long in cities("", zones["zone"]):
        if city == zone.split("/")[-1].replace("_", " "):
            city = None
        if city or long:
            found[zone] = [city or ""] + (three(long) if long else [])
    for group, all_names in zones["metazone"].items():
        if group in zone_groups and "long" in all_names:
            found["@" + group] = three(all_names["long"])
    found["()"] = [pattern["localePattern"], pattern["localeSeparator"]]
    return found


def section(tag, default):
    parts = tag.split("-")[1:]
    if any(p.islower() and len(p) > 4 for p in parts):
        return parts[-1]
    return "-".join(p for p in parts if p != default)


levels = load("core/coverageLevels.json")["effectiveCoverageLevels"]
levels_version = load("core/package.json")["version"].removesuffix(".0")
tags = sorted(t for t, level in levels.items()
              if level in ("modern", "moderate") and t != "und")
languages = {}
for tag in tags:
    languages.setdefault(tag.split("-")[0], []).append(tag)

out = package / "data/languages"
names_out = package / "data/names"
total = {out: 0, names_out: 0}
sizes = {}
for folder in total:
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob("*.txt"):
        old.unlink()


def write(folder, language, variants, default, base, read_one):
    """One file: the language, then what each variant has
    that differs."""
    text = []

    def lines_of(lines):
        for key, fields in lines.items():
            assert not any(c in f for f in fields for c in "\t\n"), (language, key)
            # a key alone keeps its tab: the variant has none
            text.append(key + "\t" + "\t".join(fields) + "\n")

    lines_of({k: f for k, f in base.items() if f})
    done = set()
    for tag in variants:
        name = section(tag, default)
        if name == "" or name in done:
            continue
        done.add(name)
        lines = read_one(tag)
        other = {k: f for k, f in lines.items() if f != base.get(k, [])}
        # what the language has and the variant has not
        other |= {k: [] for k, f in base.items() if f and k not in lines
                  and k not in "so"}
        if other or folder == out:
            text.append(f"={name}\n")
            lines_of(other)
    body = "".join(text)
    # up to the new line before the first variant
    sizes[folder, language] = len(body.partition("\n=")[0].encode())
    (folder / f"{language}.txt").write_text(body, encoding="utf-8", newline="\n")
    total[folder] += len(body.encode())


for language, variants in languages.items():
    default = script_of(language)
    base = read(language)
    by_script = {}
    scripts = {t.split("-")[1] for t in variants
               if re.fullmatch("[a-z]+-[A-Z][a-z]{3}(-.*)?", t)} - {default}
    for full, target in likely.items():
        m = re.fullmatch(language + "-([A-Z]{2})", full)
        if m and target.split("-")[1] in scripts:
            by_script.setdefault(target.split("-")[1], []).append(m[1])
    base["s"] = [f"{s}:{','.join(sorted(r))}" for s, r in sorted(by_script.items())]
    base["o"] = [likely[language].split("-")[2], default]
    write(out, language, variants, default, base, read)
    write(names_out, language, variants, default, names_of(language), names_of)
print(len(languages), "languages,", len(tags), "locales,", total[out],
      "bytes, names", total[names_out])

# ---- the modules with one value for each language

KEYWORDS = {"as", "is", "or", "in", "if", "on", "to", "do"}


def value_name(language):
    return language + "_" if language in KEYWORDS else language


english = load("localenames-full/main/en/languages.json")
english = english["main"]["en"]["localeDisplayNames"]["languages"]
sorting = package / "data/sorting"
code = ["""// ext/locale/src/locale/languages/languages.sndl
//! One value for each language that the package
//! has. A program carries those that it names.
//!
//! Written by scripts/locale_tables.py.

import ext/locale { Locale, languageFrom }
"""]
for language in languages:
    order = f'embed("data/sorting/{language}.txt")' if (
        sorting / f"{language}.txt").exists() else '""'
    code.append(f"""
/// {english[language]}.
pub let {value_name(language)}: Locale = comptime {{
  languageFrom("{language}",
    embed("data/languages/{language}.txt"),
    {sizes[out, language]}, {order}) }}
""")
code.append("""
/// Every language of the package.
///
/// A program that calls it carries them all.
pub fn allLanguages(): List<Locale> = [
""" + "".join(f"  {value_name(x)},\n" for x in languages) + "]\n")
path = package / "src/locale/languages/languages.sndl"
path.parent.mkdir(parents=True, exist_ok=True)
path.write_text("".join(code), newline="\n")

code = ["""// ext/locale/src/locale/names/names.sndl
//! Names of languages, scripts, regions and time
//! zones, in one value for each language they are
//! written in.
//!
//! Written by scripts/locale_tables.py.

import ext/locale { Names, namesFrom }
"""]
for language in languages:
    code.append(f"""
/// Names in {english[language]}.
pub let {value_name(language)}: Names = comptime {{
  namesFrom("{language}",
    embed("data/names/{language}.txt"),
    {sizes[names_out, language]}) }}
""")
code.append("""
/// The names in every language of the package.
///
/// A program that calls it carries them all.
pub fn allNames(): List<Names> = [
""" + "".join(f"  {value_name(x)},\n" for x in languages) + "]\n")
path = package / "src/locale/names/names.sndl"
path.parent.mkdir(parents=True, exist_ok=True)
path.write_text("".join(code), newline="\n")

# ---- what is not of one language

aliases = supplemental("aliases")["metadata"]["alias"]
old = {k: v["_replacement"] for k, v in aliases["languageAlias"].items()
       if re.fullmatch("[a-z]{2,3}", k) and "-" not in v["_replacement"]
       and v["_replacement"] in languages}
# CLDR has the data of Bokmål under `no`
old |= {"nb": "no", "nob": "no"}
old_regions = {k: v["_replacement"].split()[0]
               for k, v in aliases["territoryAlias"].items()
               if re.fullmatch("[A-Z]{2}", k)}
first = {}
for region, day in supplemental("weekData")["weekData"]["firstDay"].items():
    if len(region) <= 3 and day != "mon":
        first.setdefault(day, []).append(region)
money = {}
for code_, f in supplemental("currencyData")["currencyData"]["fractions"].items():
    if code_ != "DEFAULT" and f["_digits"] != "2":
        money.setdefault(f["_digits"], []).append(code_)


# the zone that CLDR has names for, by each other name
other_zones = {}
for zone in load("bcp47/bcp47/timezone.json")["keyword"]["u"]["tz"].values():
    if isinstance(zone, dict) and "_alias" in zone:
        first_one, *others = zone["_alias"].split()
        other_zones |= dict.fromkeys(others, first_one)


def wrapped(text):
    lines, line = [], ""
    for word in text.split():
        if len(line) + len(word) > 60:
            lines.append(line)
            line = ""
        assert len(word) < 70, word
        line += word + " "
    lines.append(line)
    return "comptime {\n  " + "\n    + ".join(f'"{x}"' for x in lines) + "\n}"


def pairs(table):
    return wrapped(" ".join(f"{a}:{b}" for a, b in sorted(table.items())))


(package / "src/locale/tables.sndl").write_text(f"""// ext/locale/src/locale/tables.sndl
// What is not of one language. Written by
// scripts/locale_tables.py.

/// The release of CLDR that the data is from.
pub let cldrRelease: Str = "{levels_version}"

// other codes of a language, and the one it has here
let oldLanguages: Str = {pairs(old)}

// regions that are no more, or have another code
let oldRegions: Str = {pairs(old_regions)}

// regions where the week does not start on Monday
let weekStarts: Str = {wrapped(" ".join(f"{r}:{d}" for d, rs in sorted(first.items()) for r in rs))}

// other names of a time zone
let otherZones: Str = {pairs(other_zones)}

// the zones that share a name, after its key
let zoneGroups: Str = {wrapped(" ".join(f"@{g} " + " ".join(sorted(z)) for g, z in sorted(zone_groups.items())))}

// currencies whose amounts do not have two digits
let moneyDigits: Str = {wrapped(" ".join(f"{c}:{d}" for d, cs in sorted(money.items()) for c in cs))}
""", newline="\n")
