"""Makes Excel files."""

import html
import re
import zipfile

from pc_tools.places import named


def make_sheet(a):
    """Rows, one per line with | between cells, to a real .xlsx. Cells that start with = are formulas."""
    R = [
        [c.strip() for c in l.strip().strip("|").split("|")]
        for l in str(a.get("rows", "")).split("\n")
        if l.strip() and not re.fullmatch(r"[|\s:-]+", l.strip())
    ]
    if not R:
        raise ValueError("No rows given.")
    esc = lambda t: html.escape(re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", t), quote=False)

    def col(i):
        return (col(i // 26 - 1) if i > 25 else "") + chr(65 + i % 26)

    def cell(r, c, v):
        k = f'r="{col(c)}{r}"' + (' s="1"' if r == 1 else "")
        n = re.sub(r"[₹,\s]", "", v)
        if v.startswith("="):
            return f"<c {k}><f>{esc(v[1:])}</f></c>"
        if re.fullmatch(r"-?(0|[1-9]\d{0,14})(\.\d+)?", n):
            return f"<c {k}><v>{n}</v></c>"
        return f'<c {k} t="inlineStr"><is><t xml:space="preserve">{esc(v)}</t></is></c>'

    P = "http://schemas.openxmlformats.org/"
    X = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    M = f'xmlns="{P}spreadsheetml/2006/main"'
    T = "application/vnd.openxmlformats-officedocument.spreadsheetml."
    w = max(map(len, R))
    wide = [min(60, max(9, *(len(r[i]) + 2 for r in R if i < len(r)))) for i in range(w)]
    f = {
        "[Content_Types].xml": f'{X}<Types xmlns="{P}package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="{T}sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="{T}worksheet+xml"/><Override PartName="/xl/styles.xml" ContentType="{T}styles+xml"/></Types>',
        "_rels/.rels": f'{X}<Relationships xmlns="{P}package/2006/relationships"><Relationship Id="rId1" Type="{P}officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>',
        "xl/workbook.xml": f'{X}<workbook {M} xmlns:r="{P}officeDocument/2006/relationships"><sheets><sheet name="Sheet1" sheetId="1" r:id="rId1"/></sheets><calcPr calcId="191029" fullCalcOnLoad="1"/></workbook>',
        "xl/_rels/workbook.xml.rels": f'{X}<Relationships xmlns="{P}package/2006/relationships"><Relationship Id="rId1" Type="{P}officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/><Relationship Id="rId2" Type="{P}officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>',
        "xl/styles.xml": f'{X}<styleSheet {M}><fonts count="2"><font><sz val="11"/><name val="Calibri"/></font><font><b/><sz val="11"/><name val="Calibri"/></font></fonts><fills count="2"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill></fills><borders count="1"><border/></borders><cellStyleXfs count="1"><xf/></cellStyleXfs><cellXfs count="2"><xf xfId="0"/><xf xfId="0" fontId="1" applyFont="1"/></cellXfs></styleSheet>',
        "xl/worksheets/sheet1.xml": f'{X}<worksheet {M}><sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews><cols>'
        + "".join(f'<col min="{i}" max="{i}" width="{x}" customWidth="1"/>' for i, x in enumerate(wide, 1))
        + "</cols><sheetData>"
        + "".join(
            f'<row r="{r}">' + "".join(cell(r, c, v) for c, v in enumerate(row) if v) + "</row>"
            for r, row in enumerate(R, 1)
        )
        + "</sheetData></worksheet>",
    }
    p = named(a, ".xlsx", "Sheet")
    with zipfile.ZipFile(p, "w", zipfile.ZIP_DEFLATED) as z:
        for k, v in f.items():
            z.writestr(k, v)
    return f"Made {p} with {len(R)} rows. Excel works out the formulas when it opens."
