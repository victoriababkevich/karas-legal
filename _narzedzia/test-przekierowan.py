#!/usr/bin/env python3
"""Test przekierowań w dniu migracji (po podpięciu domen do Vercel).

    python3 _narzedzia/test-przekierowan.py

Dla każdego wiersza tabeli _do-migracji/przekierowania-stara-strona.csv sprawdza, czy
https://karas-legal.com<stary_adres> odpowiada przekierowaniem 301/308 PROSTO na oczekiwany adres,
a adres docelowy odpowiada 200. Do tego warianty domen (http, www, bez www, vercel.app).
"""
import csv, os, ssl, urllib.request, urllib.error
NOWA = "https://www.karas-chacia.com"
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

class Stop(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None
op = urllib.request.build_opener(Stop)

def zapytaj(url):
    try:
        r = op.open(urllib.request.Request(url, headers={"User-Agent": "test-przekierowan"}), timeout=20)
        return r.status, r.headers.get("Location")
    except urllib.error.HTTPError as e:
        return e.code, e.headers.get("Location")
    except Exception as e:
        return str(e), None

def oczekiwany(dest):
    return dest if dest.startswith("http") else NOWA + dest

bledy = 0; ok = 0
def sprawdz(url, cel):
    global bledy, ok
    st, loc = zapytaj(url)
    if st in (301, 308) and loc == cel:
        ok += 1
    else:
        bledy += 1
        print(f"BŁĄD  {url}\n      jest: {st} → {loc}\n      ma być: 301/308 → {cel}")

testy = []
with open(os.path.join(root, "_do-migracji/przekierowania-stara-strona.csv"), encoding="utf-8") as f:
    for row in csv.DictReader(f, delimiter=";"):
        s, d = row["stary_adres"].strip(), row["nowy_adres"].strip()
        if not s or not d:
            continue
        if s == "/*":
            s = "/jakis-nieistniejacy-adres"
        elif s == "/blog/post/*":
            s = "/blog/post/12"
        elif s.startswith("/strony/https:"):
            continue
        testy.append((s, oczekiwany(d)))
testy.append(("/strony/subwencje_PFR%20", NOWA + "/sprawy_subwencje-pfr.html"))

for s, cel in testy:
    sprawdz("https://karas-legal.com" + s, cel)
# warianty domen: jeden skok (http → https robi Vercel automatycznie, to dopuszczalny dodatkowy skok)
sprawdz("https://www.karas-legal.com/kontakt", NOWA + "/kontakt.html")
sprawdz("https://karas-chacia.com/kontakt.html", NOWA + "/kontakt.html")
sprawdz("https://karas-legal.vercel.app/kontakt.html", NOWA + "/kontakt.html")
sprawdz("https://karas-legal.vercel.app/", NOWA + "/")
# cele odpowiadają 200
for cel in sorted({c.split("#")[0] for _, c in testy if c.startswith(NOWA)}):
    st, _ = zapytaj(cel)
    if st != 200:
        bledy += 1
        print(f"BŁĄD  cel {cel} → {st}")
    else:
        ok += 1
print(f"\nOK: {ok}   BŁĘDY: {bledy}")
