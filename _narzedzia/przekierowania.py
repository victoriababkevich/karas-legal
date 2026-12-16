#!/usr/bin/env python3
"""Buduje vercel.json na dzień migracji (wersja produkcyjna na www.karas-chacia.com).

Źródło przekierowań starej domeny: _do-migracji/przekierowania-stara-strona.csv
(kolumny: stary_adres;nowy_adres;dopasowanie;uwagi). Po zmianie tabeli uruchom ponownie:
    python3 _narzedzia/przekierowania.py

Co robi vercel.json:
- karas-legal.vercel.app i karas-chacia.com (bez www) → https://www.karas-chacia.com (ten sam adres podstrony),
- karas-legal.com / www.karas-legal.com → wg tabeli, jednym skokiem na pełny nowy adres,
  nieznane wpisy bloga → /publikacje.html, wszystko inne → strona główna,
- stałe przekierowania nowej strony (PDF-y, 4 stare aktualności),
- nagłówki bezpieczeństwa; BEZ noindex (strona ma być widoczna w Google).
"""
import csv, json, os, re
NOWA = "https://www.karas-chacia.com"
STARA_HOST = r"^(www\.)?karas-legal\.com$"
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(root)

def has(host):
    return [{"type": "host", "value": host}]

def zrodlo(path):
    """Ścieżka ze starej strony → wzorzec Vercel (bez znaków specjalnych)."""
    if path == "/strony/subwencje_PFR":
        return "/strony/subwencje_PFR(.*)"          # także wariant ze spacją na końcu (%20)
    if path.startswith("/strony/https:"):
        return "/strony/https(.*)/strony/kariera"   # błędny link ze starej strony
    if re.search(r"[:()*+?]", path):
        raise SystemExit(f"Znak specjalny w adresie, dopisz obsługę: {path}")
    return path

def cel(dest):
    return dest if dest.startswith("http") else NOWA + dest

redirects = [
    # „/:path*” w Vercelu nie łapie gołego „/” — strona główna potrzebuje osobnej reguły
    {"source": "/", "has": has(r"^karas-legal\.vercel\.app$"), "destination": NOWA + "/", "permanent": True},
    {"source": "/:path*", "has": has(r"^karas-legal\.vercel\.app$"), "destination": NOWA + "/:path*", "permanent": True},
    {"source": "/:path*", "has": has(r"^karas-chacia\.com$"), "destination": NOWA + "/:path*", "permanent": True},
]
ogolne = {}
strona_glowna = None
with open("_do-migracji/przekierowania-stara-strona.csv", encoding="utf-8") as f:
    for row in csv.DictReader(f, delimiter=";"):
        stary, nowy = row["stary_adres"].strip(), row["nowy_adres"].strip()
        if not stary or not nowy:
            continue
        if stary.endswith("*"):
            ogolne[stary] = nowy
            continue
        if stary == "/":
            strona_glowna = nowy
            continue
        redirects.append({"source": zrodlo(stary), "has": has(STARA_HOST), "destination": cel(nowy), "permanent": True})
if "/blog/post/*" in ogolne:
    redirects.append({"source": "/blog/post/:id*", "has": has(STARA_HOST), "destination": cel(ogolne["/blog/post/*"]), "permanent": True})
redirects.append({"source": "/", "has": has(STARA_HOST), "destination": cel(strona_glowna or ogolne.get("/*", "/")), "permanent": True})
redirects.append({"source": "/:path*", "has": has(STARA_HOST), "destination": cel(ogolne.get("/*", "/")), "permanent": True})

# stałe przekierowania nowej strony (bez warunku hosta) — z dotychczasowego vercel.json
stare = json.load(open("vercel.json", encoding="utf-8"))
redirects += [r for r in stare.get("redirects", []) if "has" not in r]

config = {
    "regions": stare.get("regions", ["fra1"]),  # funkcja formularzy we Frankfurcie
    "headers": [
        {"source": "/(.*)", "headers": [
            {"key": "X-Content-Type-Options", "value": "nosniff"},
            {"key": "Referrer-Policy", "value": "strict-origin-when-cross-origin"},
            {"key": "Permissions-Policy", "value": "camera=(), microphone=(), geolocation=(), payment=(), usb=()"},
            {"key": "X-Frame-Options", "value": "SAMEORIGIN"},
            {"key": "Content-Security-Policy", "value": "frame-ancestors 'self'; base-uri 'self'; object-src 'none'; upgrade-insecure-requests"},
        ]},
        {"source": "/fonts/(.*)", "headers": [
            {"key": "Cache-Control", "value": "public, max-age=31536000, immutable"},
        ]},
    ],
    "redirects": redirects,
}
json.dump(config, open("vercel.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
open("vercel.json", "a").write("\n")
print(f"vercel.json: {len(redirects)} przekierowań, noindex usunięty")
