#!/usr/bin/env python3
"""
Generator grafik do udostępnień (og:image, 1200×630 JPG) dla karas-legal.

Uruchomienie (z głównego folderu repo):
    python3 _narzedzia/og_grafiki.py            # wszystkie grafiki
    python3 _narzedzia/og_grafiki.py sukcesy    # tylko sukces_*.html
    python3 _narzedzia/og_grafiki.py sukces_nowa-sprawa.html   # jeden sukces

Wymaga: pip install pillow fonttools brotli

Dla nowego sukcesu: dodaj plik sukces_<nazwa>.html, uruchom skrypt z nazwą pliku,
a w <head> strony ustaw og:image / twitter:image na
https://<domena>/images/og/sukces-<nazwa>.jpg (bez „.html”).

Grafika sukcesu: tytuł z <h1>, kwota wyciągnięta z tytułu (np. „1,75 mln zł”),
etykieta z .hero-chip, tło w barwach marki i małe logo.
"""
import glob
import html
import io
import os
import re
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont
from fontTools.ttLib import TTFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "images", "og")
W, H = 1200, 630
NAVY = (9, 28, 46)
NAVY2 = (17, 40, 64)
TEAL = (32, 169, 185)
TEAL_LIGHT = (127, 217, 227)
WHITE = (255, 255, 255)
MUTED = (170, 190, 205)

_font_cache = {}


def font(weight, size):
    """Plus Jakarta Sans z folderu fonts/ (woff2 → TTF w pamięci)."""
    key = (weight, size)
    if key not in _font_cache:
        if weight not in _font_cache:
            f = TTFont(os.path.join(ROOT, "fonts", f"plus-jakarta-sans-{weight}.woff2"))
            f.flavor = None
            buf = io.BytesIO()
            f.save(buf)
            _font_cache[weight] = buf.getvalue()
        _font_cache[key] = ImageFont.truetype(io.BytesIO(_font_cache[weight]), size)
    return _font_cache[key]


def background():
    """Granatowe tło z delikatną turkusową poświatą i cienką linią akcentu."""
    img = Image.new("RGB", (W, H), NAVY)
    # pionowy gradient granat → nieco jaśniejszy granat
    grad = Image.linear_gradient("L").resize((W, H))
    img = Image.composite(Image.new("RGB", (W, H), NAVY2), img, grad.point(lambda v: v // 2))
    glow = Image.new("L", (W, H), 0)
    ImageDraw.Draw(glow).ellipse((W - 520, -360, W + 260, 360), fill=90)
    ImageDraw.Draw(glow).ellipse((-300, H - 220, 320, H + 300), fill=45)
    glow = glow.filter(ImageFilter.GaussianBlur(140))
    img = Image.composite(Image.new("RGB", (W, H), TEAL), img, glow)
    d = ImageDraw.Draw(img)
    d.rectangle((0, H - 6, W, H), fill=TEAL)
    return img


def logo(height):
    im = Image.open(os.path.join(ROOT, "logo_transparent.png")).convert("RGBA")
    im = im.crop(im.getbbox())
    w = round(im.width * height / im.height)
    return im.resize((w, height), Image.LANCZOS)


def paste(img, im, xy):
    base = img.convert("RGBA")
    base.alpha_composite(im, xy)
    return base.convert("RGB")


def wrap(draw, text, fnt, max_w, max_lines):
    words, lines, cur = text.split(), [], ""
    for w in words:
        test = (cur + " " + w).strip()
        if draw.textlength(test, font=fnt) <= max_w:
            cur = test
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        while draw.textlength(lines[-1] + "…", font=fnt) > max_w:
            lines[-1] = lines[-1].rsplit(" ", 1)[0]
        lines[-1] = lines[-1].rstrip(" ,—–-") + "…"
    return lines


def save(img, name):
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, name)
    q = 88
    while True:
        img.save(path, "JPEG", quality=q, optimize=True, progressive=True)
        if os.path.getsize(path) < 300_000 or q <= 60:
            break
        q -= 6
    print(f"{name}: {os.path.getsize(path) // 1024} KB")


# ── grafika główna ──────────────────────────────────────────────
def og_default():
    img = background()
    lg = logo(150)
    img = paste(img, lg, ((W - lg.width) // 2, 175))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((W // 2 - 40, 372, W // 2 + 40, 376), 2, fill=TEAL)
    t = "Kancelaria dla biznesu · Warszawa"
    size = 40
    while d.textlength(t, font=font(600, size)) > 560:  # mieści się w kwadratowym kadrze (630 px)
        size -= 1
    f = font(600, size)
    d.text(((W - d.textlength(t, font=f)) // 2, 405), t, font=f, fill=WHITE)
    save(img, "og-default.jpg")


# ── wspólnicy ───────────────────────────────────────────────────
PARTNERS = {
    "zbigniew-karas": "Zbigniew Karaś",
    "lukasz-chacia": "Łukasz Chacia",
}


def og_partner(slug, name):
    img = background()
    ph = Image.open(os.path.join(ROOT, "images", f"{slug}.webp")).convert("RGB")
    pw = 500
    scale = max(pw / ph.width, H / ph.height)
    ph = ph.resize((round(ph.width * scale), round(ph.height * scale)), Image.LANCZOS)
    left = (ph.width - pw) // 2
    ph = ph.crop((left, 0, left + pw, H))
    # miękkie przejście zdjęcia w tło po prawej
    mask = Image.new("L", (pw, H), 255)
    md = ImageDraw.Draw(mask)
    for i in range(120):
        md.line((pw - 120 + i, 0, pw - 120 + i, H), fill=round(255 * (1 - i / 120)))
    img.paste(ph, (0, 0), mask)
    d = ImageDraw.Draw(img)
    x = 560
    fn = font(800, 66)
    first, last = name.split(" ", 1)
    d.text((x, 190), first, font=fn, fill=WHITE)
    d.text((x, 268), last, font=fn, fill=WHITE)
    d.rounded_rectangle((x, 372, x + 64, 376), 2, fill=TEAL)
    d.text((x, 398), "Wspólnik zarządzający · Adwokat", font=font(600, 30), fill=TEAL_LIGHT)
    lg = logo(64)
    img = paste(img, lg, (x, 500))
    save(img, f"og-{slug}.jpg")


# ── sukcesy ─────────────────────────────────────────────────────
AMOUNT = re.compile(r"(?:ponad\s+)?\d+(?:,\d+)?\s*(?:mln|mld|tys\.)\s*zł")


def og_sukces(path):
    s = open(path, encoding="utf-8").read()
    h1 = re.search(r"<h1[^>]*>(.*?)</h1>", s, re.S).group(1)
    title = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", h1)).split())
    chip = re.search(r'<div class="hero-chip">([^<]*)</div>', s)
    chip = html.unescape(chip.group(1)).strip() if chip else "Sukces kancelarii"
    m = AMOUNT.search(title)
    amount = m.group(0).replace("ponad ", "ponad ") if m else None

    img = background()
    img = paste(img, logo(52), (80, 60))
    d = ImageDraw.Draw(img)
    x, maxw = 80, W - 160
    # etykieta (chip)
    fc = font(700, 22)
    label = chip.upper()
    tw = d.textlength(label, font=fc)
    d.rounded_rectangle((x, 160, x + tw + 36, 202), 21, outline=TEAL, width=2, fill=(14, 52, 72))
    d.text((x + 18, 167), label, font=fc, fill=TEAL_LIGHT)
    y = 236
    if amount:
        fa = font(800, 92)
        d.text((x, y - 8), amount, font=fa, fill=TEAL)
        y += 118
        ft, lh, maxl = font(700, 40), 52, 3
    else:
        ft, lh, maxl = font(800, 54), 68, 4
    for line in wrap(d, title, ft, maxw, maxl):
        d.text((x, y), line, font=ft, fill=WHITE)
        y += lh
    d.text((x, H - 62), "Sukcesy kancelarii · Karaś Chacia i Wspólnicy", font=font(500, 22), fill=MUTED)
    name = "sukces-" + os.path.basename(path)[len("sukces_"):-len(".html")] + ".jpg"
    save(img, name)


def main(args):
    os.chdir(ROOT)
    if not args or args == ["wszystko"]:
        og_default()
        for slug, name in PARTNERS.items():
            og_partner(slug, name)
        args = ["sukcesy"]
    for a in args:
        if a == "sukcesy":
            for p in sorted(glob.glob("sukces_*.html")):
                og_sukces(p)
        elif a == "domyslna":
            og_default()
        elif a == "wspolnicy":
            for slug, name in PARTNERS.items():
                og_partner(slug, name)
        else:
            og_sukces(a)


if __name__ == "__main__":
    main(sys.argv[1:])
