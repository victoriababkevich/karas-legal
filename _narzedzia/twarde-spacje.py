#!/usr/bin/env python3
"""
Twarde spacje (&nbsp;) w widocznym tekście stron HTML: usuwa „zguby” (pojedyncze
litery i krótkie słowa na końcu wiersza) i nie pozwala rozdzielać liczb od jednostek.

Uruchomienie (z głównego folderu repo):
    python3 _narzedzia/twarde-spacje.py              # wszystkie *.html, zapisuje zmiany
    python3 _narzedzia/twarde-spacje.py --proba      # tylko raport, bez zapisu
    python3 _narzedzia/twarde-spacje.py plik.html    # wybrane pliki

Zasady (tylko węzły tekstowe w <body>):
  a) po jednoliterowych słowach: a i o u w z (także wielką literą),
  b) po słowach: na do od po za ze we że ku by to (także wielką literą),
  c) liczba + krótkie słowo/jednostka: „12 lat”, „650+ klientów”, „1,5 mln zł”, „2014 r.”, „10 maja”,
  d) po skrótach: r. ul. al. Al. nr tel. art. ust. lit. pkt § s. sp. (np. „sp. k.”),
  e) przed myślnikiem „–” i „—”.
Pomija: <head>, <script> (w tym JSON-LD), <style>, <svg>, <pre>, <code>, <textarea>,
atrybuty znaczników, komentarze, adresy e-mail i URL-e.
Skrypt jest idempotentny: ponowne uruchomienie niczego nie zmienia.
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NB = "&nbsp;"
SKIP = ("script", "style", "svg", "pre", "code", "textarea", "title")

# granica przed słowem: początek tekstu, biały znak, nawias/cudzysłów otwierający albo &nbsp;
B = r"(^|[\s(„\"'«]|&nbsp;)"
# następny wyraz nie może być e-mailem ani adresem WWW
NOT_URL = r"(?![^\s<]*@)(?!https?:)(?!www\.)"

ONE = "aiouwzAIOUWZ"
TWO = ["na", "do", "od", "po", "za", "ze", "we", "że", "ku", "by", "to"]
TWO = TWO + [w.capitalize() for w in TWO]
ABBR_ANY = ["ul.", "al.", "Al.", "nr", "tel.", "art.", "ust.", "lit.", "pkt", "§", "s.", "sp."]

RULES = [
    # a) jednoliterowe
    (re.compile(B + r"([" + ONE + r"]) " + NOT_URL + r"(?=\S)"), r"\1\2" + NB),
    # b) krótkie słowa
    (re.compile(B + r"(" + "|".join(TWO) + r") " + NOT_URL + r"(?=\S)"), r"\1\2" + NB),
    # c) liczba + wyraz zaczynający się małą literą lub jednostka (zł, mln, tys., %, r.)
    #    (tylko krótkie wyrazy do 12 liter, żeby nie tworzyć zbyt długich, nierozdzielnych ciągów)
    (re.compile(r"(?<![\w.,])(\d[\d.,]*\+?) (?=%|zł|[a-ząćęłńóśźż][a-ząćęłńóśźżA-ZĄĆĘŁŃÓŚŹŻ]{0,11}(?![a-ząćęłńóśźżA-ZĄĆĘŁŃÓŚŹŻ]))"), r"\1" + NB),
    (re.compile(r"\b(mln|mld|tys\.) (?=zł)"), r"\1" + NB),
    # d) skróty (po „r.” tylko przed małą literą lub cyfrą, żeby nie sklejać zdań)
    (re.compile(B + r"(" + "|".join(re.escape(a) for a in ABBR_ANY) + r") " + NOT_URL + r"(?=\S)"), r"\1\2" + NB),
    (re.compile(r"(?<![\w])(r\.) (?=[a-ząćęłńóśźż0-9])"), r"\1" + NB),
    # e) przed myślnikiem
    (re.compile(r" (?=[–—])"), NB),
]

TOKEN = re.compile(r"(<!--.*?-->|<[^>]+>)", re.S)


def fix_text(t):
    n = 0
    while True:
        changed = False
        for rx, rep in RULES:
            t2, k = rx.subn(rep, t)
            if k:
                t, n, changed = t2, n + k, True
        if not changed:
            return t, n


def process(src):
    i = src.find("<body")
    if i < 0:
        return src, 0
    head, body = src[:i], src[i:]
    parts = TOKEN.split(body)
    total = 0
    skip = []  # stos pomijanych znaczników
    for k, part in enumerate(parts):
        if k % 2 == 1:  # znacznik lub komentarz
            m = re.match(r"<(/?)([a-zA-Z0-9]+)", part)
            if m:
                closing, name = m.group(1) == "/", m.group(2).lower()
                if name in SKIP:
                    if closing and skip and skip[-1] == name:
                        skip.pop()
                    elif not closing and not part.endswith("/>"):
                        skip.append(name)
            continue
        if skip or not part.strip():
            continue
        parts[k], n = fix_text(part)
        total += n
    return head + "".join(parts), total


def main(argv):
    proba = "--proba" in argv
    files = [a for a in argv if a.endswith(".html")] or sorted(glob.glob(os.path.join(ROOT, "*.html")))
    suma = 0
    for f in files:
        src = open(f, encoding="utf-8").read()
        out, n = process(src)
        suma += n
        if n:
            print(f"{os.path.basename(f)}: {n}")
            if not proba:
                open(f, "w", encoding="utf-8").write(out)
    print(f"RAZEM: {suma}" + (" (próba, bez zapisu)" if proba else ""))


if __name__ == "__main__":
    main(sys.argv[1:])
