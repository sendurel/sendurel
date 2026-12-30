# ext/xlsx/scripts/check_files.py <folder> <program>
# Behind check-files.sh, which says what it does.
import datetime as dt
import math
import os
import random
import subprocess
import sys

import openpyxl
import xlsxwriter
from openpyxl.styles import Font

folder, program = sys.argv[1:3]
D, T = dt.datetime, dt.time


def values(rng, n):
    """Rows of cells of every kind."""
    texts = ["", "plain", "a & b < c > \"d\"", " blanks ", "two\nlines",
             "árvíztűrő tükörfúrógép", "\U0001F600 emoji", "_x0041_ stays",
             "=1+1", "0012", "x" * 32767, "tab\there", "\x01 control", "TRUE"]
    out = []
    for _ in range(n):
        row = []
        for _ in range(rng.randrange(0, 12)):
            k = rng.randrange(9)
            if k == 0:
                row.append(None)
            elif k == 1:
                row.append(rng.choice(texts[1:]))
            elif k == 2:
                row.append(rng.randrange(-10**12, 10**12))
            elif k == 3:
                row.append(rng.choice([0.1, -2.5e-9, 1e300, math.pi, 1 / 3,
                                       5e-324, rng.random() * 1e6]))
            elif k == 4:
                row.append(rng.random() < 0.5)
            elif k == 5:
                row.append(D(1900, 1, 1) + dt.timedelta(
                    days=rng.randrange(0, 2_900_000),
                    seconds=rng.randrange(86400)))
            elif k == 6:
                row.append(dt.date(1900, 3, 1)
                           + dt.timedelta(days=rng.randrange(0, 200_000)))
            elif k == 7:
                row.append(T(rng.randrange(24), rng.randrange(60), rng.randrange(60)))
            else:
                row.append(dt.timedelta(hours=rng.randrange(0, 500),
                                        minutes=rng.randrange(60)))
        out.append(row)
    return out


def by_openpyxl(path, rng, epoch1904=False):
    book = openpyxl.Workbook()
    if epoch1904:
        book.epoch = openpyxl.utils.datetime.CALENDAR_MAC_1904
    sheet = book.active
    sheet.title = "Első & <lap>"
    for row in values(rng, 300):
        if epoch1904:
            row = [None if isinstance(v, (dt.date, D)) and v.year < 1905 else v
                   for v in row]
        # openpyxl writes no `_x0001_`, and does not mark
        # a text that looks like one
        sheet.append([None if isinstance(v, str) and ("\x01" in v or "_x" in v) else v
                      for v in row])
        for c in sheet[sheet.max_row]:
            if c.data_type == "f":
                c.data_type = "s"
    sheet.column_dimensions["B"].width = 30
    sheet.freeze_panes = "C4"
    more = book.create_sheet("Formulas")
    more["A1"], more["A2"], more["C5"] = 1, 2, "=SUM(A1:A2)"
    more["D7"] = "#N/A"
    more["XFD1048576"] = "last"
    more.merge_cells("F1:G2")
    more["F1"] = "merged"
    more["A1"].font = Font(bold=True)
    book.create_sheet("Hidden").sheet_state = "hidden"
    book.create_sheet("Empty")
    book.save(path)


def by_xlsxwriter(path, rng, **options):
    book = xlsxwriter.Workbook(path, options)
    sheet = book.add_worksheet("Data")
    kinds = {D: "yyyy-mm-dd hh:mm:ss", dt.date: "d mmm yyyy", T: "h:mm AM/PM",
             dt.timedelta: "[h]:mm"}
    formats = {k: book.add_format({"num_format": f}) for k, f in kinds.items()}
    for i, row in enumerate(values(rng, 300)):
        for j, v in enumerate(row):
            if v is None:
                sheet.write_blank(i, j, None, formats[T])
            elif isinstance(v, str):
                # openpyxl does not read this form in a cell
                if not (options.get("constant_memory") and "_x" in v):
                    sheet.write_string(i, j, v)
            elif isinstance(v, bool):
                sheet.write_boolean(i, j, v)
            elif type(v) in kinds:
                if options.get("date_1904") and isinstance(v, dt.date) and v.year < 1905:
                    continue
                sheet.write_datetime(i, j, v, formats[type(v)])
            else:
                sheet.write_number(i, j, v)
    more = book.add_worksheet("More")
    bold = book.add_format({"bold": True})
    more.write_rich_string("A1", "some ", bold, "bold", " text")
    more.write_formula("A2", "=1/0", None, "#DIV/0!")
    more.write_formula("A3", '="a"&"b"', None, "ab")
    more.write_formula("A4", "=1=1", None, True)
    more.write_array_formula("A5:A6", "{=SUM(B1:B2*C1:C2)}", None, 12)
    more.write_formula("A7", "=TODAY()", formats[dt.date], 46380)
    more.write_url("A8", "https://example.org/?a=1&b=2", string="link")
    more.set_column("B:D", 17.5)
    more.freeze_panes(1, 0)
    if not options.get("constant_memory"):
        more.add_table("F1:G3", {"columns": [{"header": "one"}, {"header": "two"}]})
    chart = book.add_chart({"type": "line"})
    chart.add_series({"values": "=Data!$A$1:$A$9"})
    more.insert_chart("J2", chart)
    pie = book.add_chart({"type": "pie"})
    pie.add_series({"values": "=Data!$A$1:$A$9"})
    book.add_chartsheet("Chart").set_chart(pie)
    book.close()


def show(v):
    """A value as the program prints it: kind, text."""
    if isinstance(v, bool):
        return "flag", str(v).upper()
    if isinstance(v, (int, float)):
        return "number", float(v)
    if isinstance(v, D):
        # what a sheet shows is right to the millisecond
        ms = round(v.microsecond / 1000)
        v = v.replace(microsecond=0) + dt.timedelta(milliseconds=ms)
        if v.time() == T():
            return "day", v.date().isoformat()
        return "datetime", v.isoformat(timespec="milliseconds" if v.microsecond else "seconds")
    if isinstance(v, dt.date):
        return "day", v.isoformat()
    if isinstance(v, T):
        return "time", v.isoformat(timespec="milliseconds" if v.microsecond else "seconds")
    if isinstance(v, dt.timedelta):
        return "elapsed", round(v.total_seconds(), 2)
    return "text", v


def formulas(path):
    book = openpyxl.load_workbook(path)
    # one over many cells is an object with the text in it
    return {(s.title, c.coordinate): ("text", getattr(c.value, "text", c.value))
            for s in book.worksheets if s.title in ("Formulas", "More")
            for c in s._cells.values() if c.data_type == "f"}


def openpyxl_cells(path):
    book = openpyxl.load_workbook(path, data_only=True)
    out = {}
    for sheet in book.worksheets:
        for row in sheet.iter_rows() if sheet.max_row < 10**6 else [
                [c] for c in sheet._cells.values()]:
            for c in row:
                if c.value is not None:
                    v = ("error", c.value) if c.data_type == "e" else show(c.value)
                    out[sheet.title, c.coordinate] = v
    return out


def own_cells(path):
    done = subprocess.run([program, "dump", path], capture_output=True)
    if done.returncode:
        sys.exit(f"{path}: {done.stdout[-300:]} {done.stderr[-300:]}")
    out = {}
    for line in done.stdout.decode().split("\n")[:-1]:
        sheet, at, kind, value = line.split("\t", 3)
        if kind == "formula":
            _, kind, value = value.split("\t", 2)
            if kind == "blank":
                continue
        value = (value.replace("\\\\", "\0").replace("\\n", "\n")
                 .replace("\\r", "\r").replace("\0", "\\"))
        if kind == "number":
            value = float(value)
        elif kind == "elapsed":
            value = round(float(value) * 86400, 2)
        elif kind == "date" or kind == "datetime" and value.endswith("T00:00:00"):
            kind, value = "day", value[:10]
        out[sheet, at] = kind, value
    return out


def same(a, b):
    if a == b:
        return True
    if a is None or b is None or a[0] != b[0]:
        return False
    if a[0] == "number":
        # LibreOffice writes 15 digits
        return math.isclose(a[1], b[1], rel_tol=1e-14)
    if a[0] in ("datetime", "time"):
        # and so a late day is off by a millisecond
        c, d = (D.fromisoformat(v[1] if v[0] == "datetime" else "2000-01-01T" + v[1])
                for v in (a, b))
        return abs(c - d) <= dt.timedelta(milliseconds=1)
    # openpyxl leaves these forms as they are, the
    # second one only in a cell with its own text
    def plain(t):
        return t.replace("_x0001_", "\x01").replace("_x005F_x", "_x")
    return a[0] == "text" and plain(a[1]) == plain(b[1])


def compare(name, a, b, worked_out=()):
    bad = [(k, a.get(k), b.get(k)) for k in sorted((set(a) | set(b)) - set(worked_out)) if not same(a.get(k), b.get(k))]
    print(f"{name}: {len(a)} cells, {len(bad)} differ")
    for k, x, y in bad[:8]:
        print("  ", k, str(x)[:90], "|", str(y)[:90])
    return len(bad)


def office(paths, to, out):
    os.makedirs(out, exist_ok=True)
    subprocess.run(["soffice", "--headless", f"-env:UserInstallation=file://{folder}/office",
                    "--convert-to", to, "--outdir", out, *paths],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return [os.path.join(out, os.path.basename(p)) for p in paths]


rng = random.Random(1)
made = [os.path.join(folder, n + ".xlsx") for n in ("openpyxl", "openpyxl1904", "writer",
                                                   "writer1904", "inline")]
by_openpyxl(made[0], rng)
by_openpyxl(made[1], rng, True)
by_xlsxwriter(made[2], rng)
by_xlsxwriter(made[3], rng, date_1904=True)
by_xlsxwriter(made[4], rng, constant_memory=True)
made += office(made, "xlsx", os.path.join(folder, "libreoffice"))
bad = 0
copies = []
for path in made:
    name = os.path.relpath(path, folder)
    theirs = openpyxl_cells(path)
    bad += compare("read  " + name, theirs, own_cells(path))
    copy = os.path.join(folder, "copy-" + name.replace("/", "-"))
    subprocess.run([program, "copy", path, copy], check=True)
    bad += compare("write " + name, theirs, openpyxl_cells(copy))
    bad += compare("formulas " + name, formulas(path), formulas(copy))
    copies.append(copy)
    # a chart's sheet has no such thing
    kept = [[getattr(s, "freeze_panes", None) for s in openpyxl.load_workbook(p).worksheets]
            for p in (path, copy)]
    if kept[0] != kept[1]:
        print("frozen", name, *kept)
        bad += 1
    by_row = os.path.join(folder, "rows-" + name.replace("/", "-"))
    subprocess.run([program, "rows", path, by_row], check=True)
    bad += compare("rows  " + name, theirs, openpyxl_cells(by_row))
    bad += compare("formulas " + name, formulas(path), formulas(by_row))
    copies.append(by_row)
for path, again in zip(copies, office(copies, "xlsx", os.path.join(folder, "again"))):
    bad += compare("office " + os.path.basename(path), openpyxl_cells(path), openpyxl_cells(again),
                   # no result in the file, and a day that changes
                   [("Formulas", "C5"), ("More", "A7")])
# what a sheet has beside its cells, also once
# LibreOffice has written it again
subprocess.run([program, "look", folder], check=True)
looks = [os.path.join(folder, f"look-{n}.xlsx") for n in ("whole", "rows")]
for path in looks + office(looks, "xlsx", os.path.join(folder, "again")):
    sheet = openpyxl.load_workbook(path).worksheets[0]
    table = sheet.tables.get("Sales")
    found = (sheet.freeze_panes, table and table.ref, table and table.autoFilter.ref,
             table and [c.name for c in table.tableColumns],
             sheet["B3"].number_format.replace('" Ft"', ' "Ft"'), sheet["B3"].value)
    right = found == ("B2", "A1:C21", "A1:C21", ["item", "sum", "count"],
                      '#,##0.00 "Ft"', 2469)
    print("look ", os.path.relpath(path, folder), "right" if right else found)
    bad += not right
sys.exit(bad > 0)
