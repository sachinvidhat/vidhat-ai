"""Exact sums."""

import re


def calculate(a):
    """Exact arithmetic. Only numbers, operators and the listed functions are allowed, nothing else can run."""
    import ast, math, operator as o, datetime
    from fractions import Fraction

    s = str(a.get("sum", "")).replace("×", "*").replace("÷", "/").replace("^", "**").replace("₹", "")
    s = (
        re.sub(r"(?<=\d),(?=\d)", "", s)
        if "(" not in s or not re.search(r"\b(min|max|round|date|days|log|comb|perm)\(", s)
        else s
    )
    s = re.sub(r"(\d+(?:\.\d+)?)\s*%\s*of\s*", r"\1/100*", s, flags=re.I)
    s = re.sub(r"(\d+(?:\.\d+)?)%(?!\s*[\d(])", r"(\1/100)", s)
    ops = {
        ast.Add: o.add,
        ast.Sub: o.sub,
        ast.Mult: o.mul,
        ast.Div: o.truediv,
        ast.FloorDiv: o.floordiv,
        ast.Mod: o.mod,
        ast.Pow: o.pow,
        ast.USub: o.neg,
        ast.UAdd: o.pos,
    }
    day = lambda y, m, d: datetime.date(int(y), int(m), int(d))
    fn = {
        "sqrt": math.sqrt,
        "round": lambda x, n=0: round(float(x), int(n)),
        "min": min,
        "max": max,
        "abs": abs,
        "log": lambda x, b=math.e: math.log(x, b),
        "log10": math.log10,
        "exp": math.exp,
        "sin": math.sin,
        "cos": math.cos,
        "tan": math.tan,
        "comb": lambda n, k: math.comb(int(n), int(k)),
        "perm": lambda n, k: math.perm(int(n), int(k)),
        "factorial": lambda n: math.factorial(int(n)) if n < 500 else 1 / 0,
        "date": day,
        "days": lambda p, q: abs((q - p).days),
    }

    def go(n):
        if isinstance(n, ast.Constant) and type(n.value) in (int, float):
            return Fraction(str(n.value))
        if isinstance(n, ast.Name) and n.id in ("pi", "e"):
            return getattr(math, n.id)
        if isinstance(n, ast.UnaryOp):
            return ops[type(n.op)](go(n.operand))
        if isinstance(n, ast.BinOp):
            x, y = go(n.left), go(n.right)
            if isinstance(n.op, ast.Pow) and (abs(y) > 1000 or abs(x) > 1e9):
                raise ValueError("That power is too big.")
            if isinstance(n.op, ast.Pow) and isinstance(x, Fraction) and isinstance(y, Fraction) and y.denominator > 1:
                x, y = float(x), float(y)
            return ops[type(n.op)](x, y)
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in fn and not n.keywords:
            return fn[n.func.id](*map(go, n.args))
        raise ValueError("Only sums are allowed here, for example 100000*(1+8/100)**3")

    v = go(ast.parse(s.strip(), mode="eval").body)
    if isinstance(v, datetime.date):
        return v.strftime("%A %d %B %Y")
    if isinstance(v, Fraction):
        return f"{s} = " + (
            str(v.numerator)
            if v.denominator == 1
            else f"{float(v):.10g}" + (f" (exactly {v.numerator}/{v.denominator})" if v.denominator < 10000 else "")
        )
    return f"{s} = {v:.10g}"
