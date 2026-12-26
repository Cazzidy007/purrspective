"""Draws the lettering and the derpy cats into design/. Gmail ignores custom fonts, so they have to be pictures.
Run after editing cats.json:  pip install playwright pillow && python tools/draw.py"""
import base64
import io
import json
import sys
from html import escape
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "design"
sys.path.insert(0, str(ROOT))
from purrspective import LOOKS, slug  # noqa: E402

INK = "#1D1426"


def font(name, file):
    data = base64.b64encode((ROOT / "tools/fonts" / file).read_bytes()).decode()
    return f"@font-face{{font-family:{name};src:url(data:font/woff2;base64,{data})}}"


CSS = (font("Bagel", "bagel-fat-one-latin-400-normal.woff2") + font("Grand", "grandstander-latin-700-normal.woff2") +
       "*{margin:0;box-sizing:border-box}body{width:600px}#p{width:600px;position:relative;overflow:hidden}")

# fur, ear/patch, inner ear, nose, eyes
CATS = [
    dict(fur="#F59A32", dark="#D9741A", eye="#D8F26B", look="cross", mouth="blep"),
    dict(fur="#2B2433", dark="#2B2433", eye="#FFE14D", look="wide", mouth="tooth", muzzle="#FFFFFF"),
    dict(fur="#9AA3B2", dark="#6B7486", eye="#FFD84A", look="wonky", mouth="blep"),
    dict(fur="#F6E7CF", dark="#6A4A3C", eye="#7FD4FF", look="sleepy", mouth="smile", mask="#6A4A3C"),
    dict(fur="#FFFFFF", dark="#F08A2C", eye="#B6E35A", look="up", mouth="blep", patch="#3A2D36"),
    dict(fur="#FFF7EC", dark="#FFF7EC", eye="#8FD0F5", look="wink", mouth="blep"),
    dict(fur="#3A3145", dark="#3A3145", eye="#9CF08B", look="down", mouth="tooth"),
]


def eyes(c):
    s, L, R, y = "", 246, 354, 158
    def ball(x, r, px, py, pr):
        return (f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c["eye"]}" stroke="{INK}" stroke-width="5"/>'
                f'<circle cx="{x+px}" cy="{y+py}" r="{pr}" fill="{INK}"/><circle cx="{x+px-pr*.35}" cy="{y+py-pr*.4}" r="{pr*.32}" fill="#fff"/>')
    k = c["look"]
    if k == "cross": s = ball(L, 29, 12, 3, 14) + ball(R, 29, -12, 3, 14)
    if k == "wide": s = ball(L, 33, 0, 0, 8) + ball(R, 33, 0, 0, 8)
    if k == "wonky": s = ball(L, 34, -11, -9, 15) + ball(R, 24, 7, 7, 11)
    if k == "up": s = ball(L, 30, 3, -13, 13) + ball(R, 30, 3, -13, 13)
    if k == "down": s = ball(L, 31, 5, 12, 16) + ball(R, 31, -5, 12, 16)
    if k == "sleepy":
        for x, lid, side in ((L, 2, "l"), (R, -7, "r")):
            s += (f'<clipPath id="{side}"><rect x="{x-40}" y="{y+lid}" width="80" height="60"/></clipPath><g clip-path="url(#{side})">{ball(x, 29, 3, 8, 13)}</g>'
                  f'<path d="M{x-30} {y+lid} H{x+30}" stroke="{INK}" stroke-width="6" stroke-linecap="round"/>')
    if k == "wink":
        s = ball(L, 32, 5, 3, 17) + f'<path d="M{R-28} {y+6} Q{R} {y-22} {R+28} {y+6}" fill="none" stroke="{INK}" stroke-width="8" stroke-linecap="round"/>'
    return s


def mouth(c):
    base = c.get("muzzle") or ("#FFFFFF" if c["fur"] in ("#2B2433",) else None)
    line = "#F3EAF7" if c["fur"] == "#3A3145" else INK
    s = f'<ellipse cx="300" cy="212" rx="50" ry="33" fill="{base}"/>' if base else ""
    if c["mouth"] == "blep":
        s += '<path d="M302 211 h26 v17 a13 13 0 0 1 -26 0 Z" fill="#FF6F91" stroke="%s" stroke-width="4"/>' % INK
    if c["mouth"] == "tooth":
        s += '<path d="M314 211 l6 17 l7 -18 Z" fill="#fff" stroke="%s" stroke-width="3" stroke-linejoin="round"/>' % INK
    s += (f'<path d="M264 204 Q282 222 300 204 Q318 222 336 204" fill="none" stroke="{line}" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>'
          f'<path d="M287 187 h26 q3 0 1 4 l-11 12 q-3 3 -6 0 l-11 -12 q-2 -4 1 -4Z" fill="#FF8FA8" stroke="{INK}" stroke-width="3"/>')
    return s


def top(i):
    bg, fg, _ = LOOKS[i]
    c = CATS[i]
    whisk = "#FFFFFF" if c["fur"] in ("#2B2433", "#3A3145") else INK
    ears = "".join(f'<g transform="{t}"><path d="M176 138 L172 72 Q174 56 190 65 L262 104 Z" fill="{f}"/>'
                   f'<path d="M191 118 L189 84 L226 105 Z" fill="#FF9FB4"/></g>'
                   for t, f in (("", c["dark"]), ("translate(600 0) scale(-1 1)", c.get("patch", c["dark"]))))
    head = f'<path d="M158 262 Q142 92 300 92 Q458 92 442 262 Z" fill="{c["fur"]}"/>'
    extra = ""
    if c["look"] in ("cross", "wonky"):
        extra += "".join(f'<path d="M{x} {97 - 4*(x == 300)} v{h}" stroke="{c["dark"]}" stroke-width="12" stroke-linecap="round"/>' for x, h in ((272, 22), (300, 34), (328, 22)))
        extra += "".join(f'<path d="{d}" stroke="{c["dark"]}" stroke-width="10" stroke-linecap="round"/>' for d in ("M160 190 l24 5", "M160 214 l26 1", "M440 190 l-24 5", "M440 214 l-26 1"))
    if "mask" in c:
        extra += f'<ellipse cx="300" cy="184" rx="102" ry="70" fill="{c["mask"]}"/>'
        whisk = "#FFF3E0"
    if "patch" in c:
        extra += (f'<path d="M330 93 Q440 100 443 212 Q388 226 338 186 Q312 150 330 93Z" fill="{c["patch"]}"/>'
                  f'<path d="M262 95 Q166 108 158 190 Q216 172 262 95Z" fill="{c["dark"]}"/>')
    whiskers = "".join(f'<path d="M{a} {b} L{x} {y}" stroke="{whisk if 158 < x < 442 else INK if bg != "#0E6B68" else "#FFF1DA"}" stroke-width="4" stroke-linecap="round"/>'
                       for a, b, x, y in ((226, 200, 182, 192), (226, 212, 180, 216), (374, 200, 418, 192), (374, 212, 420, 216)))
    m = mouth(c)
    if "mask" in c:
        m = m.replace(f'fill="none" stroke="{INK}"', 'fill="none" stroke="#FFF3E0"')
    tail = f'<path d="M508 262 C 520 190 566 208 556 152 C 550 118 516 126 524 150" fill="none" stroke="{c["dark"]}" stroke-width="28" stroke-linecap="round"/>'
    paws = "".join(f'<g><rect x="{x}" y="222" width="76" height="66" rx="33" fill="{c.get("muzzle", c.get("mask", c["fur"]))}" stroke="{INK}" stroke-width="5"/>'
                   f'<path d="M{x+27} 266 v15 M{x+49} 266 v15" stroke="{INK}" stroke-width="5" stroke-linecap="round"/></g>' for x in (106, 418))
    return f"""<div id="p" style="height:296px;background:{bg}">
<div style="position:absolute;top:12px;width:600px;text-align:center;font:34px/1 Bagel;color:{fg}">Purrspective</div>
<svg width="600" height="296" style="position:absolute;top:0;left:0">{tail}{ears}{head}{extra}{eyes(c)}{whiskers}{m}
<path d="M30 296 V268 Q30 246 52 246 H548 Q570 246 570 268 V296 Z" fill="#fff"/>{paws}</svg></div>"""


def bottom(cat, i):
    bg, fg, strap = LOOKS[i]
    n = len(cat["thought"])
    size = 54 if n < 45 else 48 if n < 75 else 42
    studs = "".join(f'<circle cx="{x}" cy="36" r="5" fill="#fff" opacity=".9"/>' for x in range(62, 560, 34) if abs(x - 300) > 30)
    paws = "".join(f'<g transform="translate({x} {y}) rotate({r}) scale(.62)" fill="{fg}" opacity=".9"><ellipse cx="0" cy="8" rx="13" ry="10"/><circle cx="-15" cy="-6" r="5.5"/><circle cx="-5" cy="-13" r="5.5"/><circle cx="6" cy="-13" r="5.5"/><circle cx="16" cy="-6" r="5.5"/></g>'
                   for x, y, r in ((244, 22, 70), (272, 12, 100), (300, 22, 76), (328, 12, 104), (356, 22, 84)))
    return f"""<div id="p" style="background:{bg};padding-bottom:30px;text-align:center">
<svg width="600" height="72" style="display:block"><path d="M30 0 H570 V36 H30Z" fill="#fff"/>
<rect x="22" y="22" width="556" height="28" rx="14" fill="{strap}"/>{studs}
<circle cx="300" cy="54" r="13" fill="none" stroke="#D99A1C" stroke-width="6"/></svg>
<div style="display:inline-block;margin-top:-8px;background:#FFD252;border:5px solid #D99A1C;border-radius:44px;padding:10px 30px 9px;font:27px/1.15 Bagel;color:{INK};max-width:520px;transform:rotate({-2 if len(cat['title']) % 2 else 2}deg)">{escape(cat['title'])}</div>
<div style="font:{size}px/1.12 Bagel;color:{fg};padding:30px 34px 0;text-wrap:balance">{escape(cat['thought'])}</div>
<svg width="600" height="36" style="display:block;margin:22px auto 8px">{paws}</svg>
<div style="font:19px/1.3 Grand;color:{fg}">A real cat, online since at least {cat['year']}</div></div>"""


def main(only=None):
    OUT.mkdir(exist_ok=True)
    cats = json.loads((ROOT / "cats.json").read_text(encoding="utf-8"))
    jobs = [(f"top-{i}", top(i)) for i in range(len(LOOKS))]
    jobs += [(slug(c), bottom(c, n % len(LOOKS))) for n, c in enumerate(cats)][:only]
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", args=["--no-sandbox"])
        page = b.new_page(viewport=dict(width=600, height=400), device_scale_factor=2)
        for name, body in jobs:
            page.set_content(f"<style>{CSS}</style>{body}")
            page.evaluate("document.fonts.ready")
            page.evaluate("p.style.height = Math.ceil(p.getBoundingClientRect().height) + 'px'")
            png = page.locator("#p").screenshot()
            Image.open(io.BytesIO(png)).convert("RGB").quantize(96, dither=0).save(OUT / f"{name}.png", optimize=True)
        b.close()
    print(len(jobs), "drawn")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else None)
