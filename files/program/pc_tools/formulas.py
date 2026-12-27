"""Works out simple Excel formulas. A file made by a program has formulas without stored values until Excel opens it once."""

import datetime
import re

REF = r"\$?([A-Z]{1,3})\$?(\d+)"
TOKEN = re.compile(
    r'"(?:[^"]|"")*"|(?:\'[^\']+\'|[A-Za-z_]\w*)!'
    + REF
    + r"(?::"
    + REF
    + r")?|"
    + REF
    + r":"
    + REF
    + r"|"
    + REF
    + r"(?![\w(])|[A-Za-z][\w.]*(?=\()|TRUE|FALSE|\d+(?:\.\d+)?(?:[eE][-+]?\d+)?%?|<>|<=|>=|[-+*/^&=<>(),]"
)


def flat(a):
    for x in a:
        if isinstance(x, list):
            yield from flat(x)
        else:
            yield x


def nums(a):
    return [x for x in flat(a) if isinstance(x, (int, float)) and not isinstance(x, bool)]


def fits(want):
    m = re.match(r"(<>|<=|>=|=|<|>)?(.*)", str(want), re.S)
    sign, w = m[1] or "=", m[2]
    try:
        w = float(w)
    except ValueError:
        w = w.lower()

    def test(x):
        x = x.lower() if isinstance(x, str) else x
        if isinstance(w, float) != isinstance(x, (int, float)):
            return sign == "<>"
        return {"=": x == w, "<>": x != w, "<": x < w, ">": x > w, "<=": x <= w, ">=": x >= w}[sign]

    return test


def total_if(r, want, s=None):
    ok = fits(want)
    return sum(v for k, v in zip(flat([r]), flat([s if s is not None else r])) if ok(k) and isinstance(v, (int, float)))


def rounded(x, n=0):
    k = 10 ** int(n)
    return (1 if x >= 0 else -1) * int(abs(x) * k + 0.5 + 1e-9) / k


FUNCTIONS = {
    "SUM": lambda *a: sum(nums(a)),
    "AVERAGE": lambda *a: sum(nums(a)) / len(nums(a)),
    "MIN": lambda *a: min(nums(a), default=0),
    "MAX": lambda *a: max(nums(a), default=0),
    "COUNT": lambda *a: len(nums(a)),
    "COUNTA": lambda *a: sum(x is not None and x != "" for x in flat(a)),
    "PRODUCT": lambda *a: __import__("math").prod(nums(a)),
    "ROUND": rounded,
    "ABS": abs,
    "INT": lambda x: x // 1,
    "IF": lambda c, a=True, b=False: a if c else b,
    "AND": lambda *a: all(flat(a)),
    "OR": lambda *a: any(flat(a)),
    "SUMIF": total_if,
    "COUNTIF": lambda r, want: sum(map(fits(want), flat([r]))),
    "SUMPRODUCT": lambda *a: sum(
        __import__("math").prod(x if isinstance(x, (int, float)) else 0 for x in row)
        for row in zip(*map(lambda r: list(flat([r])), a))
    ),
}


def column(letters):
    n = 0
    for c in letters:
        n = n * 26 + ord(c) - 64
    return n


def fill_in(book):
    """Replaces every formula in an openpyxl workbook with its value. What it cannot work out stays empty. Returns how many failed."""
    seen, failed = {}, set()

    def value(sheet, col, row):
        key = (sheet.title, col, row)
        if key in seen:
            if seen[key] is seen:
                raise ValueError("the formula needs itself")
            return seen[key]
        v = sheet.cell(row, col).value
        if isinstance(v, str) and v.startswith("="):
            seen[key] = seen
            try:
                v = work_out(sheet, v[1:])
            except Exception:
                failed.add(key)
                v = None
        seen[key] = v
        return v

    def area(sheet, a, b, c, d):
        cols, rows = sorted((column(a), column(c))), sorted((int(b), min(int(d), sheet.max_row)))
        return [value(sheet, x, y) for y in range(rows[0], rows[1] + 1) for x in range(cols[0], cols[1] + 1)]

    def work_out(sheet, f):
        if f.count("^") > 1 or re.search(r"(^|[(,=+*/-])\s*-[^-+*/(]*\^", f):
            raise ValueError("powers and signs are read differently by Excel")
        out, held, at = [], [], 0
        for m in TOKEN.finditer(f):
            if f[at : m.start()].strip():
                raise ValueError("unknown: " + f[at : m.start()])
            at = m.end()
            t = m[0]
            if "!" in t and not t.startswith('"'):
                name, where = t.rsplit("!", 1)
                s2 = book[name.strip("'")]
            else:
                s2, where = sheet, t
            r = re.fullmatch(REF + "(?::" + REF + ")?", where)
            if t.startswith('"'):
                held.append(t[1:-1].replace('""', '"'))
                out.append(f"H[{len(held) - 1}]")
            elif r:
                held.append(area(s2, *r.groups()) if r[3] else value(s2, column(r[1]), int(r[2])))
                if held[-1] is None:
                    held[-1] = 0
                out.append(f"H[{len(held) - 1}]")
            elif t in ("TRUE", "FALSE"):
                out.append(t.title())
            elif t[0].isalpha():
                out.append(f"F[{t.upper().replace('_XLFN.', '')!r}]")
            elif t.endswith("%"):
                out.append(f"({t[:-1]}/100)")
            else:
                out.append({"^": "**", "=": "==", "<>": "!=", "&": "+"}.get(t, t))
        if f[at:].strip():
            raise ValueError("unknown: " + f[at:])
        if "&" in f:
            held[:] = [
                x if isinstance(x, (str, list)) else str(int(x) if isinstance(x, float) and x == int(x) else x)
                for x in held
            ]
        return eval("".join(out), {"__builtins__": {}}, {"H": held, "F": FUNCTIONS})  # only numbers, H, F and signs

    todo = [
        (s, c.column, c.row)
        for s in book
        for r in s.iter_rows()
        for c in r
        if isinstance(c.value, str) and c.value[:1] == "="
    ]
    results = [(s, col, row, value(s, col, row)) for s, col, row in todo]
    for s, col, row, v in results:
        s.cell(row, col).value = v if isinstance(v, (int, float, str, bool, datetime.date)) else None
    return len(failed)


if __name__ == "__main__":  # formulas.py from.xlsx to.xlsx ...
    import sys

    import openpyxl

    for a, b in zip(sys.argv[1::2], sys.argv[2::2]):
        w = openpyxl.load_workbook(a)
        if fill_in(w):  # some are too special: the values Excel stored are the better source
            w = openpyxl.load_workbook(a, data_only=True)
        w.save(b)
