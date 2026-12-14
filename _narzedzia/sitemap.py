#!/usr/bin/env python3
"""Generuje sitemap.xml ze wszystkich stron *.html w katalogu głównym.

Uruchom z katalogu repo:  python3 _narzedzia/sitemap.py
Data zmiany (lastmod) = data ostatniego commita pliku w git (albo data pliku, jeśli niezacommitowany).
Pomija: 404.html i strony z <meta name="robots" content="noindex">.
"""
import glob, os, re, subprocess, datetime
DOMENA = "https://www.karas-chacia.com"
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(root)

def lastmod(f):
    try:
        d = subprocess.run(["git", "log", "-1", "--format=%cs", "--", f],
                           capture_output=True, text=True).stdout.strip()
        dirty = subprocess.run(["git", "status", "--porcelain", "--", f],
                               capture_output=True, text=True).stdout.strip()
        if d and not dirty:
            return d
    except FileNotFoundError:
        pass
    return datetime.date.fromtimestamp(os.path.getmtime(f)).isoformat()

urls = []
for f in sorted(glob.glob("*.html")):
    if f == "404.html":
        continue
    txt = open(f, encoding="utf-8").read()
    if re.search(r'<meta name="robots" content="[^"]*noindex', txt):
        continue
    loc = DOMENA + "/" if f == "index.html" else f"{DOMENA}/{f}"
    urls.append((loc, lastmod(f)))
urls.sort(key=lambda u: (u[0] != DOMENA + "/", u[0]))

with open("sitemap.xml", "w", encoding="utf-8") as out:
    out.write('<?xml version="1.0" encoding="UTF-8"?>\n')
    out.write('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n')
    for loc, d in urls:
        out.write(f"  <url><loc>{loc}</loc><lastmod>{d}</lastmod></url>\n")
    out.write("</urlset>\n")
print(f"sitemap.xml: {len(urls)} adresów")
