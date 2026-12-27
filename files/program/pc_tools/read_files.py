"""Text out of Word, PDF, Excel and PowerPoint files."""

import html
import os
import re
import sys
import zipfile

from pc_tools.settings import HERE


def docx_text(p):
    x = zipfile.ZipFile(p).read("word/document.xml").decode("utf-8", "replace")
    return html.unescape(re.sub(r"<[^>]+>", "", re.sub(r"</w:p>|<w:br/>", "\n", x)))


def pdf_text(p):
    sys.path.insert(0, os.path.join(HERE, "program", "lib"))
    import pypdf

    r = pypdf.PdfReader(p)
    out, n = [], 0
    if r.is_encrypted and not r.decrypt(""):
        raise ValueError("That PDF needs a password.")
    for i, g in enumerate(r.pages, 1):
        x = (g.extract_text() or "").strip()
        out.append(f"[page {i} of {len(r.pages)}]\n{x}")
        n += len(x)
        if n > 24000:
            break
    if n < 20:
        raise ValueError(
            "That PDF is only pictures of pages, with no text inside. Add screenshots of the pages to the chat instead."
        )
    return "\n".join(out)


def xlsx_text(p):
    z = zipfile.ZipFile(p)
    X = lambda n: z.read(n).decode("utf-8", "replace")
    tx = lambda s: html.unescape("".join(re.findall(r"<t(?: [^>]*)?>(.*?)</t>", s, re.S)))
    S = (
        [tx(x) for x in re.findall(r"<si>(.*?)</si>", X("xl/sharedStrings.xml"), re.S)]
        if "xl/sharedStrings.xml" in z.namelist()
        else []
    )
    rel = {
        m[1]: m[2]
        for t in re.findall(r"<Relationship [^>]*>", X("xl/_rels/workbook.xml.rels"))
        if (m := (None, *(re.search(k + r'="([^"]+)"', t)[1] for k in ("Id", "Target"))))
    }
    out = []
    for t in re.findall(r"<sheet [^>]*>", X("xl/workbook.xml")):
        f = rel[re.search(r'r:id="([^"]+)"', t)[1]].lstrip("/")
        f = f if f.startswith("xl/") else "xl/" + f
        out.append("[sheet: " + html.unescape(re.search(r'name="([^"]*)"', t)[1]) + "]")
        for row in re.findall(r"<row[^>]*>(.*?)</row>", X(f), re.S)[:400]:
            cells = []
            for at, body in re.findall(r"<c ([^>]*?)(?:/>|>(.*?)</c>)", row, re.S):
                v = re.search(r"<v>(.*?)</v>", body, re.S)
                ref = re.search(r'r="([A-Z]+\d+)"', at)
                k = re.search(r't="(\w+)"', at)
                val = (
                    S[int(v[1])]
                    if v and k and k[1] == "s"
                    else tx(body) if k and k[1] == "inlineStr" else html.unescape(v[1]) if v else ""
                )
                fo = re.search(r"<f[^>]*>(.*?)</f>", body, re.S)
                if val or fo:
                    cells.append(f"{ref[1] if ref else ''}: {val}" + (f" (={html.unescape(fo[1])})" if fo else ""))
            if cells:
                out.append(" | ".join(cells))
    return "\n".join(out)


def pptx_text(p):
    z = zipfile.ZipFile(p)
    N = sorted(
        (n for n in z.namelist() if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)),
        key=lambda n: int(re.search(r"\d+", n)[0]),
    )
    return "\n".join(
        f"[slide {i}]\n"
        + "\n".join(
            html.unescape("".join(re.findall(r"<a:t>(.*?)</a:t>", g, re.S)))
            for g in re.findall(r"<a:p>.*?</a:p>", z.read(n).decode("utf-8", "replace"), re.S)
        )
        for i, n in enumerate(N, 1)
    )
