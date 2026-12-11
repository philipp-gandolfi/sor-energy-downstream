# SPDX-License-Identifier: Apache-2.0
"""Build paired, fixed-pagination working papers from the Markdown sources."""

import argparse
from datetime import datetime, timezone
import os
from pathlib import Path
import re
import subprocess
from xml.sax.saxutils import escape

from lxml import html
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph, Spacer, Table, TableStyle

HERE = Path(__file__).resolve().parent
FONT_PATH = Path("/usr/share/fonts/truetype/dejavu")
EDITIONS = {
    "DE": ("Arbeitspapier", "für Downstream-Energie",
           "Von der Bezugsoption zur nominierbaren Versorgung", "Unabhängiges Arbeitspapier"),
    "EN": ("Working paper", "for Downstream Energy",
           "From a supply option to an executable nomination", "Independent working paper"),
}
W, H = A4
LEFT = 51
WIDTH = W - 2 * LEFT
INK = colors.HexColor("#162a30")
MUTED = colors.HexColor("#40575d")
ACCENT = colors.HexColor("#13595b")
HERO = colors.HexColor("#133b41")
LINE = colors.HexColor("#cbd9d9")
TINT = colors.HexColor("#edf5f3")
STRIPE = colors.HexColor("#f5f8f8")
WHITE = colors.white


def register_fonts(path):
    files = {
        "Sans": "DejaVuSans.ttf", "SansBold": "DejaVuSans-Bold.ttf",
        "SansItalic": "DejaVuSans-Oblique.ttf", "SansBoldItalic": "DejaVuSans-BoldOblique.ttf",
        "Serif": "DejaVuSerif.ttf", "Mono": "DejaVuSansMono.ttf",
    }
    for name, filename in files.items():
        pdfmetrics.registerFont(TTFont(name, str(path / filename)))
    pdfmetrics.registerFontFamily("Sans", normal="Sans", bold="SansBold", italic="SansItalic",
                                  boldItalic="SansBoldItalic")


def style(size, leading, font="Sans", colour=INK, align=TA_LEFT):
    return ParagraphStyle("paper", fontName=font, fontSize=size, leading=leading,
                          textColor=colour, alignment=align, splitLongWords=False)


STYLES = {
    "body": style(9.65, 14.05),
    "small": style(8.35, 12.1, colour=MUTED),
    "table": style(8.65, 12.5),
    "number": style(8.65, 12.5, align=TA_RIGHT),
    "head": style(8.6, 12.1, "SansBold", WHITE),
    "head_number": style(8.6, 12.1, "SansBold", WHITE, TA_RIGHT),
    "h2": style(23, 28, "Serif"),
    "h2_cover": style(17, 21, "Serif"),
    "h3": style(12, 15.5, "SansBold", ACCENT),
    "callout": style(9.2, 13.5),
    "flow": style(8, 11.8),
}


def rich(node):
    result = escape(node.text or "")
    for child in node:
        value = rich(child)
        if child.tag == "strong":
            value = f"<b>{value}</b>"
        elif child.tag in {"em", "i"}:
            value = f"<i>{value}</i>"
        elif child.tag == "code":
            value = f'<font name="Mono" size="8">{value}</font>'
        elif child.tag == "a":
            url = escape(child.get("href", ""), {'"': "&quot;"})
            value = f'<a href="{url}" color="#13595b"><u>{value}</u></a>'
        elif child.tag == "br":
            value = "<br/>"
        result += value + escape(child.tail or "")
    return re.sub(r"\s+", " ", result).strip() if len(result) > 0 else result


def para(value, kind="body"):
    return Paragraph(value, STYLES[kind])


def layout_table(node, cover=False):
    headers = node.xpath("./thead/tr/th")
    content = node.xpath("./tbody/tr")
    num_cols = len(headers)
    fractions = {2: (.33, .67), 3: (.34, .21, .45), 6: (.24, .13, .16, .09, .10, .28)}
    widths = [.84, .16] if cover else fractions[num_cols]
    align_number = [cover and i == num_cols - 1 or
                    "right" in (header.get("style") or "") for i, header in enumerate(headers)]
    rows = [[para(rich(cell), "head_number" if align_number[i] else "head")
             for i, cell in enumerate(headers)]]
    for row in content:
        rows.append([para(rich(cell), "number" if align_number[i] else "table")
                     for i, cell in enumerate(row)])
    table = Table(rows, colWidths=[WIDTH * ratio for ratio in widths], hAlign="LEFT")
    table.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("BACKGROUND", (0, 0), (-1, 0), ACCENT),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, STRIPE]),
        ("LINEBELOW", (0, 1), (-1, -1), 0.4, LINE),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 4 if cover else 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4 if cover else 6),
    ]))
    return table


def callout(node):
    box = Table([[para(rich(node), "callout")]], colWidths=[WIDTH], hAlign="LEFT")
    box.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), TINT),
        ("LINEBEFORE", (0, 0), (0, 0), 2.2, ACCENT),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ]))
    return box


def flow(node):
    boxes = []
    for cell in node:
        title, detail = (rich(part) for part in cell)
        boxes.append(para(f'<font color="#13595b"><b>{title}</b></font><br/>{detail}', "flow"))
    table = Table([boxes], colWidths=[WIDTH / len(boxes)] * len(boxes), hAlign="LEFT")
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), TINT),
        ("LINEABOVE", (0, 0), (-1, 0), 2, ACCENT),
        ("INNERGRID", (0, 0), (-1, -1), 3, WHITE),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]))
    return table


def blocks(parent, cover):
    for node in parent:
        kind = node.get("class")
        if node.tag == "h2":
            yield para(rich(node), "h2_cover" if cover else "h2"), (6 if cover else 12)
        elif node.tag == "h3":
            yield Spacer(1, 4), 0
            yield para(rich(node), "h3"), 7
        elif node.tag == "p":
            yield para(rich(node)), 7.5
        elif node.tag == "table":
            yield layout_table(node, cover), 11
        elif node.tag in {"ul", "ol"}:
            for n, item in enumerate(node, 1):
                prefix = f"{n}." if node.tag == "ol" else "•"
                yield Paragraph(rich(item), STYLES["body"], bulletText=prefix), 5.0
        elif kind == "callout":
            yield callout(node), 9.5
        elif kind == "flow":
            yield flow(node), 10
        elif kind == "fine":
            yield para(rich(node), "small"), 7
        elif kind == "cover-index":
            yield from blocks(node, cover)
        else:
            raise ValueError(f"Unknown page block: {node.tag} {kind!r}")


def page_edges(canvas, language, page):
    work, _, _, evidence = EDITIONS[language]
    canvas.setStrokeColor(LINE)
    canvas.setLineWidth(.6)
    canvas.line(LEFT, H - 55, W - LEFT, H - 55)
    canvas.line(LEFT, 45, W - LEFT, 45)
    canvas.setFillColor(ACCENT)
    canvas.setFont("SansBold", 8.7)
    canvas.drawString(LEFT, H - 46, "GANDOLFI INSIGHT")
    canvas.drawRightString(W - LEFT, 31, f"{page:02} / 08")
    canvas.setFillColor(MUTED)
    canvas.setFont("Sans", 7.9)
    canvas.drawRightString(W - LEFT, H - 46, f"{work} · 1.0 · {language}")
    canvas.drawString(LEFT, 31, "SAMPLE DATA · " + evidence)


def cover_hero(canvas, language, top):
    work, subtitle, deck, _ = EDITIONS[language]
    height = 181
    canvas.setFillColor(HERO)
    canvas.rect(LEFT, top - height, WIDTH, height, stroke=0, fill=1)
    x = LEFT + 27
    canvas.setFillColor(colors.HexColor("#b9dbd5"))
    canvas.setFont("SansBold", 8.3)
    canvas.drawString(x, top - 29, f"{work.upper()} · VERSION 1.0")
    canvas.setFillColor(WHITE)
    canvas.setFont("Serif", 29)
    canvas.drawString(x, top - 69, "Smart Order Routing")
    canvas.drawString(x, top - 103, subtitle)
    canvas.setFillColor(colors.HexColor("#d5ebe6"))
    canvas.setFont("Sans", 10)
    canvas.drawString(x, top - 128, deck)
    canvas.setStrokeColor(colors.HexColor("#62908e"))
    canvas.line(x, top - 143, W - LEFT - 27, top - 143)
    canvas.setFont("Sans", 8.15)
    canvas.drawString(x, top - 160, "Philipp Gandolfi · Gandolfi Insight · Basel · ORCID 0009-0001-6326-384X")
    return top - height - 15


def build(language, output):
    pages = (HERE / f"{language}.md").read_text(encoding="utf-8").split("<!-- page -->")
    if len(pages) != 8:
        raise ValueError(f"{language} requires eight matched pages")
    filename = output / f"SOR_Energy_Downstream_{language}_v1.0.pdf"
    canvas = Canvas(str(filename), pagesize=A4, invariant=True, pageCompression=1, lang=language.lower())
    canvas.setTitle(f"Smart Order Routing {EDITIONS[language][1]} · v1.0")
    canvas.setAuthor("Philipp Gandolfi")
    canvas.setCreator("Gandolfi Insight · Working Paper")
    canvas.setSubject("Downstream supply, quote release, and nomination · SAMPLE DATA")
    canvas.setKeywords("downstream energy, supply routing, nomination, operations, ULSD")
    for n, page in enumerate(pages, 1):
        markup = subprocess.run(["pandoc", "--from=markdown+raw_html", "--to=html5", "--wrap=none"],
                                input=page, encoding="utf-8", capture_output=True, check=True).stdout
        parent = html.fragment_fromstring(markup, create_parent="main")
        chapter_title = parent.xpath("./h2")[0].text_content()
        canvas.bookmarkPage(f"page-{n}")
        canvas.addOutlineEntry(chapter_title, f"page-{n}", level=0)
        page_edges(canvas, language, n)
        y = cover_hero(canvas, language, H - 74) if n == 1 else H - 78
        for item, gap in blocks(parent, n == 1):
            _, height = item.wrap(WIDTH, H)
            y -= height
            x = LEFT
            if isinstance(item, Paragraph) and item.bulletText:
                item.style = ParagraphStyle("list", parent=item.style, leftIndent=14)
                _, updated_height = item.wrap(WIDTH, H)
                y -= updated_height - height
            if y < 58:
                raise ValueError(f"{language}, page {n}: block exceeds body by {58 - y:.1f} pt")
            item.drawOn(canvas, x, y)
            y -= gap
        canvas.showPage()
    canvas.save()
    print(filename.name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=FONT_PATH)
    parser.add_argument("--output", type=Path, default=HERE)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    build_epoch = int(datetime(2026, 12, 11, tzinfo=timezone.utc).timestamp())
    os.environ.setdefault("SOURCE_DATE_EPOCH", str(build_epoch))
    register_fonts(args.fonts)
    for language in EDITIONS:
        build(language, args.output)


if __name__ == "__main__":
    main()
