"""Makes Word files."""

import html
import re
import zipfile

from pc_tools.places import named


def make_word(a):
    """Markdown to a real .docx, with nothing to install."""
    esc = lambda t: html.escape(re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", t), quote=False)

    def runs(t):
        o = ""
        for part in re.split(r"(\*\*.+?\*\*|\*[^*\s][^*]*\*|`[^`]+`)", t):
            if not part:
                continue
            k, s = (
                ("<w:b/><w:bCs/>", part[2:-2])
                if part.startswith("**") and len(part) > 4
                else (
                    ("<w:i/>", part[1:-1])
                    if part.startswith("*") and len(part) > 2
                    else (
                        ('<w:rFonts w:ascii="Consolas" w:hAnsi="Consolas"/>', part[1:-1])
                        if part.startswith("`") and len(part) > 2
                        else ("", part)
                    )
                )
            )
            o += f'<w:r>{"<w:rPr>" + k + "</w:rPr>" if k else ""}<w:t xml:space="preserve">{esc(s)}</w:t></w:r>'
        return o

    para = (
        lambda t, st="", num="": f'<w:p><w:pPr>{f"<w:pStyle w:val={chr(34)}{st}{chr(34)}/>" if st else ""}{num}</w:pPr>{runs(t)}</w:p>'
    )
    body, L, i, nl = [], str(a.get("markdown", "")).replace("\r", "").split("\n"), 0, 1
    while i < len(L):
        s = L[i].strip()
        m = re.match(r"(#{1,4})\s+(.*)", s)
        b = re.match(r"[-*•]\s+(.*)", s)
        n = re.match(r"\d+[.)]\s+(.*)", s)
        if (
            s.startswith("|")
            and i + 1 < len(L)
            and re.fullmatch(r"\|?[\s:|-]+\|?", L[i + 1].strip())
            and "-" in L[i + 1]
        ):
            rows = [s]
            i += 2
            while i < len(L) and L[i].strip().startswith("|"):
                rows.append(L[i].strip())
                i += 1
            rows = [[c.strip() for c in r.strip("|").split("|")] for r in rows]
            w = max(map(len, rows))
            bd = "".join(
                f'<w:{e} w:val="single" w:sz="4" w:color="999999"/>'
                for e in ("top", "left", "bottom", "right", "insideH", "insideV")
            )
            body.append(
                f'<w:tbl><w:tblPr><w:tblW w:w="5000" w:type="pct"/><w:tblBorders>{bd}</w:tblBorders></w:tblPr><w:tblGrid>{"<w:gridCol w:w=%s/>" % (chr(34) + str(9026 // w) + chr(34)) * w}</w:tblGrid>'
                + "".join(
                    "<w:tr>"
                    + "".join(
                        f"<w:tc><w:tcPr><w:tcW w:w=\"{9026 // w}\" w:type=\"dxa\"/></w:tcPr>{para(('**' + c.strip('*') + '**') if k == 0 and c else c)}</w:tc>"
                        for c in r + [""] * (w - len(r))
                    )
                    + "</w:tr>"
                    for k, r in enumerate(rows)
                )
                + "</w:tbl><w:p/>"
            )
            continue
        if m:
            body.append(para(m[2], f"Heading{min(len(m[1]), 3)}"))
        elif b:
            body.append(para(b[1], "", '<w:numPr><w:ilvl w:val="0"/><w:numId w:val="1"/></w:numPr>'))
        elif n:
            if not (i and re.match(r"\d+[.)]\s", L[i - 1].strip())):
                nl += 1
            body.append(para(n[1], "", f'<w:numPr><w:ilvl w:val="0"/><w:numId w:val="{nl}"/></w:numPr>'))
        elif s and not re.fullmatch(r"-{3,}|```\w*", s):
            body.append(para(s))
        i += 1
    W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
    X = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    P = "http://schemas.openxmlformats.org/"
    T = "application/vnd.openxmlformats-officedocument.wordprocessingml."
    head = (
        lambda k, z: f'<w:style w:type="paragraph" w:styleId="Heading{k}"><w:name w:val="heading {k}"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/><w:pPr><w:keepNext/><w:spacing w:before="280" w:after="100"/><w:outlineLvl w:val="{k - 1}"/></w:pPr><w:rPr><w:b/><w:bCs/><w:sz w:val="{z}"/><w:szCs w:val="{z}"/></w:rPr></w:style>'
    )
    lvl = (
        lambda i, f, t: f'<w:abstractNum w:abstractNumId="{i}"><w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="{f}"/><w:lvlText w:val="{t}"/><w:lvlJc w:val="left"/><w:pPr><w:ind w:left="720" w:hanging="360"/></w:pPr></w:lvl></w:abstractNum>'
    )
    f = {
        "[Content_Types].xml": f'{X}<Types xmlns="{P}package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="{T}document.main+xml"/><Override PartName="/word/styles.xml" ContentType="{T}styles+xml"/><Override PartName="/word/numbering.xml" ContentType="{T}numbering+xml"/></Types>',
        "_rels/.rels": f'{X}<Relationships xmlns="{P}package/2006/relationships"><Relationship Id="rId1" Type="{P}officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>',
        "word/_rels/document.xml.rels": f'{X}<Relationships xmlns="{P}package/2006/relationships"><Relationship Id="rId1" Type="{P}officeDocument/2006/relationships/styles" Target="styles.xml"/><Relationship Id="rId2" Type="{P}officeDocument/2006/relationships/numbering" Target="numbering.xml"/></Relationships>',
        "word/styles.xml": f'{X}<w:styles {W}><w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:cs="Nirmala UI"/><w:sz w:val="22"/><w:szCs w:val="22"/></w:rPr></w:rPrDefault><w:pPrDefault><w:pPr><w:spacing w:after="140" w:line="276" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults><w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style>{head(1, 34)}{head(2, 28)}{head(3, 24)}</w:styles>',
        "word/numbering.xml": f'{X}<w:numbering {W}>{lvl(0, "bullet", "•")}{lvl(1, "decimal", "%1.")}<w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num>'
        + "".join(
            f'<w:num w:numId="{k}"><w:abstractNumId w:val="1"/><w:lvlOverride w:ilvl="0"><w:startOverride w:val="1"/></w:lvlOverride></w:num>'
            for k in range(2, nl + 1)
        )
        + "</w:numbering>",
        "word/document.xml": f'{X}<w:document {W}><w:body>{"".join(body)}<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440" w:header="708" w:footer="708" w:gutter="0"/></w:sectPr></w:body></w:document>',
    }
    p = named(a, ".docx", "Document")
    with zipfile.ZipFile(p, "w", zipfile.ZIP_DEFLATED) as z:
        for k, v in f.items():
            z.writestr(k, v)
    return f"Made {p}"
