#!/usr/bin/env python3
"""Builds the eight half-year PDFs from content.py. See README.md."""
import argparse
import math
import re
from pathlib import Path

import weasyprint

from content import SEC, TESTS, WB

HERE = Path(__file__).resolve().parent
AUTHOR = "אתר החשבון לכיתה ה׳"
CLASSLINE = "חשבון לכיתה ה׳, הכנה למבחן מחצית א׳."
CELL = 15.36
LETTERS = "אבגד"
KEY_NOTE = ("מקבלים גם שברים שווי ערך, אלא אם התבקש צמצום עד הסוף, מכנה מסוים "
            "או כתיבה כמספר מעורב.")


# ----------------------------------------------------------------- inline markup
def frac(n, d):
    return f'<span class="fr"><span class="n">{n}</span><span class="d">{d}</span></span>'


def atom(tok):
    m = re.fullmatch(r"(?:(\d+)_)?(\d+)/(\d+)", tok)
    if not m:
        return None
    whole, n, d = m.groups()
    if not whole:
        return frac(n, d)
    return f'<span class="mx"><span class="whole">{whole}</span>{frac(n, d)}</span>'


def rich(s):
    """Hebrew running text: {a/b} fractions, [] boxes, LTR maths kept LTR."""
    s = s.replace("<", "&lt;").replace(">", "&gt;")
    holds = []

    def hold(h):
        holds.append(h)
        return f"\x00{len(holds) - 1}\x00"

    # a run of numbers, fractions and operators reads left to right
    term = r"\(?(?:\{[\d_/]+\}|\[\]|\d(?:[\d,]*\d)?°?)\)?"
    op = r"(?:\s*(?:&lt;|&gt;|[+−×÷=])\s*)"

    def ltr(m):
        # one box per token: WeasyPrint does not reorder mixed inline content reliably
        toks = re.findall(r"\(?\{[\d_/]+\}\)?|\(?\[\]\)?|\(?\d(?:[\d,]*\d)?°?\)?|&lt;|&gt;|[+−×÷=]", m.group(0))
        atoms = []
        for t in toks:
            t = re.sub(r"\{([\d_/]+)\}", lambda f: atom(f[1]), t).replace("[]", '<span class="box sm"></span>')
            cls = "a f" if 'class="fr"' in t else "a"
            atoms.append(f'<span class="{cls}">{t}</span>')
        return hold(f'<span class="run">{"".join(atoms)}</span>')

    s = re.sub(rf"{term}(?:{op}{term})+", ltr, s)
    s = re.sub(r"\{([\d_/]+)\}", lambda m: hold(f'<span class="run ifr"><span class="a f">{atom(m[1])}</span></span>'), s)
    # capital-letter names (angles, sides) and degrees
    s = re.sub(r"\d+°", lambda m: hold(f'<span class="ltr">{m[0]}</span>'), s)
    # a lone comparison sign must not be mirrored by the RTL paragraph
    s = re.sub(r"&lt;|&gt;", lambda m: hold(f'<span class="ltr">{m[0]}</span>'), s)
    while "\x00" in s:
        s = re.sub(r"\x00(\d+)\x00", lambda m: holds[int(m[1])], s)
    return s


def mathline(expr, cls="math"):
    out = []
    for tok in expr.split(" "):
        a = atom(tok)
        if a:
            out.append(f'<span class="a">{a}</span>')
        else:
            t = tok.replace("<", "&lt;").replace(">", "&gt;")
            t = t.replace("[]", '<span class="box sm"></span>')
            out.append(f'<span class="a">{t}</span>')
    return f'<div class="{cls}">{"".join(out)}</div>'


# ----------------------------------------------------------------------- figures
def grid_svg(cols, rows, cw=CELL, ch=CELL, color="#b9c1d3"):
    W, H = cols * cw, rows * ch
    lines = "".join(f'<line x1="{i*cw+.5}" y1="0" x2="{i*cw+.5}" y2="{H+1}"/>' for i in range(cols + 1))
    lines += "".join(f'<line x1="0" y1="{j*ch+.5}" x2="{W+1}" y2="{j*ch+.5}"/>' for j in range(rows + 1))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W+1}pt" height="{H+1}pt" '
            f'viewBox="0 0 {W+1} {H+1}" stroke="{color}" stroke-width=".7">{lines}</svg>')


def quad_svg(points, marked):
    """Quadrilateral with lettered vertices (in order) and an arc at one angle."""
    W, H = 160, 106
    xy = {n: (x, y) for n, x, y in points}
    names = [n for n, _, _ in points]
    cx, cy = sum(p[0] for p in xy.values()) / 4, sum(p[1] for p in xy.values()) / 4
    pts = " ".join(f"{x},{y}" for x, y in xy.values())
    s = [f'<polygon points="{pts}" fill="none" stroke="#111111" stroke-width="1.5"/>']
    i = names.index(marked)
    ox, oy = xy[marked]
    ends = []
    for other in (names[i - 1], names[(i + 1) % 4]):
        dx, dy = xy[other][0] - ox, xy[other][1] - oy
        d = math.hypot(dx, dy)
        ends.append((ox + 13 * dx / d, oy + 13 * dy / d))
    (ax, ay), (bx, by) = ends
    sweep = 1 if (ax - ox) * (by - oy) - (ay - oy) * (bx - ox) > 0 else 0
    s.append(f'<path d="M{ax:.1f},{ay:.1f} A13,13 0 0 {sweep} {bx:.1f},{by:.1f}" fill="none" '
             'stroke="#111111" stroke-width="1.1"/>')
    for n, (x, y) in xy.items():
        d = math.hypot(x - cx, y - cy)
        s.append(f'<text x="{x + 10 * (x - cx) / d:.1f}" y="{y + 10 * (y - cy) / d + 3.8:.1f}" '
                 f'text-anchor="middle">{n}</text>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}pt" height="{H}pt" viewBox="0 0 {W} {H}" '
            f'font-family="AssistantL" font-weight="600" font-size="11">{"".join(s)}</svg>')


def angle_examples():
    """Sample sketches for the draw-four-angles question (answer key)."""
    items = [("חדה", 45), ("ישרה", 90), ("קהה", 120), ("שטוחה", 180)]
    out = []
    for name, deg in items:
        ox, oy, r = 45, 46, 36
        c, sn = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        if deg == 90:
            mark = f'<path d="M{ox+8},{oy} L{ox+8},{oy-8} L{ox},{oy-8}" fill="none"/>'
        else:
            mark = (f'<path d="M{ox+11},{oy} A11,11 0 0 0 {ox+11*c:.1f},{oy-11*sn:.1f}" fill="none"/>')
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="90pt" height="54pt" viewBox="0 0 90 54" '
               f'stroke="#111111" stroke-width="1.3">'
               f'<line x1="{ox}" y1="{oy}" x2="{ox+r}" y2="{oy}"/>'
               f'<line x1="{ox}" y1="{oy}" x2="{ox+r*c:.1f}" y2="{oy-r*sn:.1f}"/>{mark}'
               f'<circle cx="{ox}" cy="{oy}" r="2" fill="#111111"/></svg>')
        out.append(f'<td>{svg_img(svg)}<div>{name}: <span class="ltr">{deg}°</span></div></td>')
    return f'<table class="examples"><tr>{"".join(out)}</tr></table>'


FONT_CSS = ""


def svg_img(svg):
    """Inline SVG with our fonts available to its <text>."""
    return svg.replace("<svg ", '<svg class="fg" ', 1)


def figure(spec):
    if isinstance(spec, tuple):
        return svg_img(quad_svg(spec[1], spec[2]))
    return svg_img((HERE / "figures" / f"{spec}.svg").read_text(encoding="utf-8"))


def fig_width(spec):
    if isinstance(spec, tuple):
        return 160
    head = (HERE / "figures" / f"{spec}.svg").read_text(encoding="utf-8")[:200]
    return float(re.search(r'width="([\d.]+)pt"', head)[1])


# --------------------------------------------------------------------- questions
def abox(cls=""):
    return f'<span class="box {cls}"></span>'


def afrac():
    return f'<span class="afr"><span class="box sm2"></span><span class="bar"></span><span class="box sm2"></span></span>'


def blank(w=80):
    return f'<span class="blank" style="width:{w}pt"></span>'


def answer_html(it, inline=False):
    kind = it["answer"]
    unit = f' <span class="unit">{it["unit"]}</span>' if it.get("unit") else ""
    lab = '<span class="lab">תשובה:</span> '
    if kind == "line":
        return f'<div class="ans">{lab}{blank()}{unit}</div>'
    if kind == "wide":
        return f'<div class="ans">{lab}{blank(280)}</div>'
    if kind == "frac":
        return f'{lab}{afrac()}'
    if kind == "mixed":
        return f'{lab}<span class="ltr">{abox("whole")}{afrac()}</span>'
    if kind == "frac3":
        return lab + " ".join([afrac()] * 3)
    if kind.startswith("order"):
        n = int(kind[-1])
        return f'<div class="ans">{lab}<span class="ltr">{"<span class=gt>&lt;</span>".join([afrac()] * n)}</span></div>'
    if kind == "two":
        return "".join(f'<div class="ans"><b>{i}.</b> {blank(150)}</div>' for i in (1, 2))
    if kind == "pair":
        return f'<div class="ans">{lab}זווית {blank(60)} וזווית {blank(60)}</div>'
    if kind == "adjopp":
        return f'<div class="ans">סמוכות: {blank(32)} ו־{blank(32)} נגדית: {blank(32)}</div>'
    if kind == "place2":
        return (f'<div class="ans"><b>א.</b> ערך ה־7 השמאלית: {blank(62)} <b>ב.</b> ערך ה־7 השנייה: {blank(62)}</div>'
                f'<div class="ans"><b>ג.</b> פי כמה גדול הערך בסעיף א׳ מהערך בסעיף ב׳? {blank(50)}</div>')
    if kind == "explain":
        return (f'<div class="ans"><span class="lab">הסבר:</span> {blank(230)}</div>'
                f'<div class="ans">{blank(290)}</div>')
    if kind == "sides":
        return (f'<div class="ans">צלעות סמוכות: {blank(50)} ו־{blank(50)}</div>'
                f'<div class="ans">צלע נגדית: {blank(50)}</div>')
    if kind == "four":
        return '<div class="ans four">' + "".join(
            f'<span><b>{c}</b> {blank(48)}</span>' for c in LETTERS) + "</div>"
    if kind == "boxes4":
        return ('<table class="draw"><tr>' +
                "".join(f"<td>{n}</td>" for n in ("חדה", "ישרה", "קהה", "שטוחה")) + "</tr></table>")
    if kind == "parts":
        return ""
    return ""


def question(num, it, points=True):
    pts = f' <span class="pts">({it["pts"]} נק׳)</span>' if points and it["pts"] else ""
    body = []
    parts = it.get("parts")
    text = rich(it["text"])
    body.append(f'<div class="txt">{text}{pts}</div>')
    if it.get("note"):
        body.append(f'<div class="note">{rich(it["note"])}</div>')
    if it.get("vertical"):
        a, b = it["vertical"]
        body.append(f'<table class="vert"><tr><td></td><td>{a}</td></tr>'
                    f'<tr class="under"><td>−</td><td>{b}</td></tr>'
                    f'<tr class="res"><td></td><td></td></tr></table>')
    if it.get("math"):
        kind = it["answer"]
        if kind in ("mixed", "frac", "frac3") :
            body.append(f'<div class="row">{mathline(it["math"], "math inl")}<span class="gap"></span>'
                        f'{answer_html(it)}</div>')
        else:
            body.append(mathline(it["math"]))
    if it.get("fig"):
        body.append(f'<div class="under-fig">{figure(it["fig"])}</div>')
    if it.get("choices"):
        body.append('<div class="choices">' + "".join(
            f'<span class="ch"><b>({LETTERS[i]})</b> {rich(c)}</span>' for i, c in enumerate(it["choices"])) + "</div>")
    if it.get("vchoices"):
        body.append("".join(f'<div class="vch"><b>({LETTERS[i]})</b> {rich(c)}</div>'
                            for i, c in enumerate(it["vchoices"])))
    if parts:
        for label, ptext, unit in parts:
            body.append(f'<div class="part"><b>{label}</b> {rich(ptext)}'
                        f'<div class="ans">{blank(105)} <span class="unit">{unit}</span></div></div>')
    if not (it.get("math") and it["answer"] in ("mixed", "frac", "frac3")):
        a = answer_html(it)
        if a:
            body.append(a if a.startswith(("<div", "<table")) else f'<div class="row">{a}</div>')
    if it.get("drawgrid"):
        cols, rows = it["drawgrid"]
        body.append(f'<div class="drawgrid">{svg_img(grid_svg(cols, rows, 19, 19, "#8b94a8"))}</div>')
        body.append(f'<div class="ans"><span class="lab">תשובה:</span> {blank()} <span class="unit">{it["unit"]}</span></div>')
        body = [b for i, b in enumerate(body) if not (i < len(body) - 2 and b.startswith('<div class="ans"><span class="lab">'))]

    side, side_w = "", 0
    if it.get("side"):
        side, side_w = figure(it["side"]), fig_width(it["side"])
    elif it.get("grid"):
        cols = 12
        side, side_w = svg_img(grid_svg(cols, it["grid"])), cols * CELL + 1
    side_td = f'<td class="side" style="width:{side_w + 10}pt">{side}</td>' if side else ""
    numtxt = "★" if num is None else f"{num}."
    return (f'<table class="q"><tr><td class="num">{numtxt}</td><td class="body">{"".join(body)}</td>'
            f'{side_td}</tr></table>')


def heading(letter, name, pts=None, unit="נקודות"):
    p = f' <span class="hp">({pts} {unit})</span>' if pts else ""
    l = f"{letter}. " if letter else ""
    return f'<h2>{l}{name}{p}</h2>'


HEB = {"A": "א", "B": "ב", "C": "ג", "D": "ד", "E": "ה", "F": "ו"}


def blocks(sections, points):
    """Heading travels with its first question so it is never stranded."""
    n, out = 0, []
    for sec, items in sections:
        total = sum(i["pts"] for i in items) if points else None
        for k, it in enumerate(items):
            n += 1
            html = question(n, it, points)
            if k == 0:
                html = f'<div class="keep">{heading(HEB[sec], SEC[sec], total)}{html}</div>'
            out.append(html)
    return "".join(out), n


def booklet(doc):
    is_test = "level" in doc
    if is_test:
        core = sum(i["pts"] for _, items in doc["sections"] for i in items)
        assert core == 100, (doc["file"], core)
        assert doc["bonus"]["pts"] == 10
    body, count = blocks(doc["sections"], is_test)
    sub = (f'{CLASSLINE} {doc["level"]}.' if is_test
           else f'{CLASSLINE} {count} תרגילים בשישה נושאים.')
    fields = f'<span>שם: {blank(120 if is_test else 140)}</span>'
    if is_test:
        fields += (f'<span>תאריך: {blank(62)}</span><span>ציון: {blank(34)} מתוך 100</span>'
                   f'<span>בונוס: {blank(28)} מתוך 10</span>')
    head = (f'<h1>{doc["title"]}</h1><div class="sub">{sub}</div><div class="fields">{fields}</div>'
            '<div class="instr">בשאלות עם אפשרויות, הקיפו את האות של התשובה הנכונה.</div>')
    if is_test:
        body += (f'<div class="keep">{heading("", "שאלת אתגר", 10, "נקודות בונוס")}'
                 f'{question(None, doc["bonus"], False)}</div>')
    return head + body, count


# -------------------------------------------------------------------- answer key
def key_row(num, it):
    ans = rich(it["ans"])
    if it.get("ansmath"):
        ans = mathline(it["ansmath"], "math inl keym")
    elif it["ans"] in (">", "<"):
        ans = f'<span class="ltr">{ans}</span>'
    why = rich(it["why"])
    extra = angle_examples() if it.get("keyfig") else ""
    numtxt = "★" if num is None else f"{num}."
    return (f'<table class="k"><tr><td class="num">{numtxt}</td><td class="kans">{ans}</td>'
            f'<td class="why">{why}{extra}</td></tr></table>')


def key(doc):
    is_test = "level" in doc
    out = [f'<h1>{doc["title"]}: תשובות והסברים</h1>',
           f'<div class="sub">{CLASSLINE}' + (f' {doc["level"]}.' if is_test else "") + "</div>",
           f'<div class="knote">{KEY_NOTE}' +
           (" ניקוד: 100 נקודות, ועוד עד 10 נקודות בונוס בנפרד." if is_test else "") + "</div>"]
    n = 0
    for sec, items in doc["sections"]:
        total = sum(i["pts"] for i in items) if is_test else None
        for k, it in enumerate(items):
            n += 1
            row = key_row(n, it)
            if is_test:
                row = row.replace('</td><td class="why">', f' <span class="pts">({it["pts"]} נק׳)</span></td><td class="why">')
            if k == 0:
                row = f'<div class="keep">{heading(HEB[sec], SEC[sec], total)}{row}</div>'
            out.append(row)
    if is_test:
        out.append(f'<div class="keep">{heading("", "שאלת אתגר", 10, "נקודות בונוס")}'
                   f'{key_row(None, doc["bonus"])}</div>')
    return "".join(out), n


# ------------------------------------------------------------------------ render
def font_css(fonts):
    css = []
    for fam, subset in (("AssistantH", "hebrew"), ("AssistantL", "latin")):
        for wt in (400, 600, 700, 800):
            f = (fonts / f"assistant-{subset}-{wt}-normal.woff2").resolve()
            assert f.is_file(), f"missing font {f}"
            css.append(f'@font-face{{font-family:{fam};font-weight:{wt};src:url("{f.as_uri()}")}}')
    return "".join(css)


def render(body, title, footer, out, fonts, cls):
    css = font_css(fonts) + (HERE / "style.css").read_text(encoding="utf-8")
    css += (f'@page{{@bottom-right{{content:"{footer}"}}'
            '@bottom-left{content:"עמוד " counter(page) " מתוך " counter(pages)}}')
    html = (f'<!DOCTYPE html><html lang="he" dir="rtl"><head><meta charset="utf-8"><title>{title}</title>'
            f'<meta name="author" content="{AUTHOR}"><style>{css}</style></head>'
            f'<body class="{cls}">{body}</body></html>')
    doc = weasyprint.HTML(string=html, base_url=str(HERE)).render()
    doc.write_pdf(out)
    print(f"{out.name}: {len(doc.pages)} pages")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fonts", type=Path, default=HERE / "fonts",
                    help="folder with the @fontsource/assistant woff2 files")
    ap.add_argument("--out", type=Path, default=HERE.parents[1] / "half-year" / "pdf")
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    for d in TESTS + [WB]:
        body, n = booklet(d)
        render(body, d["title"], d["title"], a.out / f'{d["file"]}.pdf', a.fonts, "book")
        kbody, kn = key(d)
        assert n == kn
        t = f'{d["title"]}, תשובות'
        render(kbody, t, t, a.out / f'{d["file"]}-answers.pdf', a.fonts, "key")
        print(f'  {d["file"]}: {n} numbered questions')


if __name__ == "__main__":
    main()
