"""One campaign per page, with continuation pages for verbose findings."""

from io import BytesIO
from pathlib import Path

import reportlab
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

from .reporting import blocks, name, provenance


def render(r):
    buf = BytesIO()
    c = Canvas(buf, pagesize=A4, invariant=True, initialFontName="Helvetica")
    for key, file in [("A", "Vera.ttf"), ("B", "VeraBd.ttf")]:
        pdfmetrics.registerFont(
            TTFont(key, str(Path(reportlab.__file__).parent / "fonts" / file))
        )
    c.setTitle("AiDefine | " + name(r))
    c.setAuthor("AiDefine")
    width, height = A4
    ink = "#FFFFFF"
    muted = "#A9C0E5"
    blue = "#5DADFF"
    panel = "#0E1C35"

    def text(x, y, value, size=10, color=ink, font="A", limit=520, right=False):
        v = str(value).replace("–", "-").replace("—", "-").replace("Δ", "Diff.")
        while size > 7 and pdfmetrics.stringWidth(v, font, size) > limit:
            size -= 0.5
        if pdfmetrics.stringWidth(v, font, size) > limit:
            while v and pdfmetrics.stringWidth(v + "...", font, size) > limit:
                v = v[:-1]
            v += "..."
        c.setFillColor(HexColor(color))
        c.setFont(font, size)
        (c.drawRightString if right else c.drawString)(x, height - y, v)

    def card(x, y, w, h, color=panel):
        c.setFillColor(HexColor(color))
        c.roundRect(x, height - y - h, w, h, 10, fill=1, stroke=0)

    def page(i, g, label):
        c.setFillColor(HexColor("#050C1B"))
        c.rect(0, 0, width, height, stroke=0, fill=1)
        text(32, 43, "AiDefine", 17, ink, "B")
        text(130, 42, "/    ADS INTELLIGENCE", 9, blue, "B")
        text(562, 42, r["as_of"], 10, muted, "A", right=True)
        text(32, 81, label, 22, ink, "B", 528)
        text(
            32,
            105,
            name(r)
            + "    /    "
            + provenance(g["totals"], r["language"] == "it")
            + "    /    "
            + r["mode"],
            10,
            blue,
            "B",
        )
        text(32, 815, "AiDefine    /    " + g["decision"]["decision"], 9, muted)
        text(
            562,
            815,
            f"{i + 1:02}   /   {len(r['groups']):02}",
            9,
            muted,
            "B",
            right=True,
        )

    for i, g in enumerate(r["groups"]):
        label, badges, sections = blocks(r, i)
        page(i, g, label)
        for j, (k, v) in enumerate(badges):
            x = 32 + j * 135
            card(x, 126, 126, 64)
            text(x + 12, 148, k, 9, muted, "B")
            text(x + 12, 174, v, 14, ink, "B", 103)
        card(32, 203, 531, 78, "#1251DC")
        text(
            46,
            226,
            "01   " + sections[0][0].upper() + "    /    " + g["decision"]["decision"],
            9,
            ink,
            "B",
        )
        for j, line in enumerate(simpleSplit(sections[0][1], "B", 13, 493)):
            text(46, 250 + j * 16, line, 13, ink, "B", 493)
        y = 301
        for ix in range(1, len(sections), 2):
            pair = sections[ix : ix + 2]
            w = 531 if len(pair) == 1 else 260
            paragraphs = [simpleSplit(v, "A", 9.5, w - 26) for _, v in pair]
            for i2, lines2 in enumerate(paragraphs):
                if len(lines2) > 20:
                    paragraphs[i2] = lines2[:19] + ["...  /  JSON"]
            size = max(64, 36 + 12 * max(map(len, paragraphs)))
            if y + size > 794:
                c.showPage()
                page(i, g, label)
                y = 126
            for col, ((title, _), lines) in enumerate(zip(pair, paragraphs, strict=True)):
                x = 32 + 271 * col
                card(x, y, w, size)
                text(x + 12, y + 20, f"{ix + col + 1:02}", 9, blue, "B")
                text(x + 35, y + 20, title, 9, muted, "B", w - 44)
                for j, line in enumerate(lines):
                    text(x + 12, y + 39 + j * 12, line, 9.5, ink, "A", w - 24)
            y += size + 8
        c.showPage()
    c.save()
    return buf.getvalue()
