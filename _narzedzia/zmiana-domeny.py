#!/usr/bin/env python3
"""Zamienia adres roboczy karas-legal.vercel.app na docelowy https://www.karas-chacia.com
we wszystkich stronach i plikach tekstowych (canonical, og:url, og:image, JSON-LD, llms.txt).

Uruchom z katalogu repo:  python3 _narzedzia/zmiana-domeny.py
Można uruchamiać wielokrotnie (drugi raz nic nie zmieni). Na końcu kontrola: 0 starych adresów.
"""
import glob, os
STARY = ["https://karas-legal.vercel.app", "http://karas-legal.vercel.app", "karas-legal.vercel.app"]
NOWY = "https://www.karas-chacia.com"
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(root)
pliki = sorted(glob.glob("*.html") + glob.glob("*.txt") + glob.glob("*.xml") + glob.glob("*.js") + glob.glob("*.css"))
razem = 0
for f in pliki:
    t = open(f, encoding="utf-8").read()
    n = t
    for s in STARY:  # najdłuższe najpierw, żeby nie zdublować https://
        n = n.replace(s, NOWY)
    n = n.replace("https://https://www.karas-chacia.com", NOWY)
    if n != t:
        ile = sum(t.count(s) for s in STARY[:2]) or t.count(STARY[2])
        razem += ile
        open(f, "w", encoding="utf-8").write(n)
        print(f"{f}: {ile}")
zostalo = sum(open(f, encoding="utf-8").read().count("vercel.app") for f in pliki)
print(f"RAZEM zamienionych: {razem}; pozostało wystąpień 'vercel.app': {zostalo}")
