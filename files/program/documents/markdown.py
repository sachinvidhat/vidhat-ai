"""Markdown to HTML."""

import html
import re


def inline(t):
    t = html.escape(t, quote=False)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"(?<![\w*])\*([^*\s][^*]*)\*(?![\w*])", r"<i>\1</i>", t)
    return re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2">\1</a>', t)


def to_html(text):
    L, out, i, lists = text.replace("\r", "").split("\n"), [], 0, []

    def close(depth=0):
        while len(lists) > depth:
            out.append(f"</{lists.pop()[0]}>")

    while i < len(L):
        raw = L[i]
        s = raw.strip()
        m = re.match(r"(#{1,4})\s+(.*)", s)
        b = re.match(r"([-*•+]|\d+[.)])\s+(.*)", s)
        if s.startswith("```"):
            close()
            i += 1
            code = []
            while i < len(L) and not L[i].strip().startswith("```"):
                code.append(L[i])
                i += 1
            out.append("<pre>" + html.escape("\n".join(code)) + "</pre>")
        elif s.startswith("|") and i + 1 < len(L) and re.fullmatch(r"\|?[\s:|-]+\|?", L[i + 1].strip()):
            close()
            row = (
                lambda r, t: "<tr>"
                + "".join(f"<{t}>{inline(c.strip())}</{t}>" for c in r.strip().strip("|").split("|"))
                + "</tr>"
            )
            out.append("<table>" + row(s, "th"))
            i += 2
            while i < len(L) and L[i].strip().startswith("|"):
                out.append(row(L[i], "td"))
                i += 1
            out.append("</table>")
            continue
        elif m:
            close()
            k = len(m[1])
            out.append(f"<h{k}>{inline(m[2])}</h{k}>")
        elif b:
            deep = len(raw) - len(raw.lstrip())
            kind = "ol" if b[1][0].isdigit() else "ul"
            while lists and (deep < lists[-1][1] or deep == lists[-1][1] and kind != lists[-1][0]):
                out.append(f"</{lists.pop()[0]}>")
            if not lists or deep > lists[-1][1]:
                lists.append((kind, deep))
                out.append(f"<{kind}>")
            out.append(
                (f'<li value="{re.match(r"[0-9]+", b[1])[0]}">' if kind == "ol" else "<li>") + inline(b[2]) + "</li>"
            )
        elif re.fullmatch(r"-{3,}|\*{3,}", s):
            close()
            out.append("<hr>")
        elif s.startswith(">"):
            close()
            out.append(f"<blockquote>{inline(s.lstrip('> '))}</blockquote>")
        elif s:
            close()
            out.append(f"<p>{inline(s)}</p>")
        i += 1
    close()
    return "\n".join(out)
