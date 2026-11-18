"""Autotest silnika. Uruchom: python se/test_silnik.py  (plik kawa.json musi leżeć w wiedza/)."""
from copy import deepcopy
from pathlib import Path

from silnik import wczytaj_baze, wnioskuj_w_przod, wnioskuj_wstecz

baza = wczytaj_baze(Path(__file__).parent / "wiedza" / "moja_dziedzina.json")

PRZYPADKI = [
    ({"uczulenie": "nie", "czas_opieki": 90, "wielkosc_mieszkania": "duże", "kontakt": "bliski kontakt", "spacery": "tak"}, "pies", ["R2", "R9", "R22"]),
    ({"uczulenie": "nie", "czas_opieki": 120, "wielkosc_mieszkania": "duże", "kontakt": "bliski kontakt", "spacery": "nie"}, "kot", ["R2", "R9", "R24"]),
    ({"uczulenie": "tak", "czas_opieki": 59, "wielkosc_mieszkania": "małe", "kontakt": "obserwacja", "spacery": "nie"}, "rybki akwariowe", ["R1", "R3", "R10"]),
    ({"uczulenie": "tak", "czas_opieki": 60, "wielkosc_mieszkania": "małe", "kontakt": "bliski kontakt", "spacery": "nie"}, "agama", ["R2", "R4", "R13"]),
    ({"uczulenie": "nie", "czas_opieki": 45, "wielkosc_mieszkania": "małe", "kontakt": "bliski kontakt", "spacery": "nie"}, "chomik", ["R1", "R6", "R17"]),
    ({"uczulenie": "nie", "czas_opieki": 90, "wielkosc_mieszkania": "duże", "kontakt": None, "spacery": "nie"}, None, ["R2", "R9"]),
]


ok = 0
for wejscie, oczekiwane, oczekiwany_slad in PRZYPADKI:
    fakty, slad = wnioskuj_w_przod(baza, wejscie)
    w_przod_ok = fakty.get("zwierze") == oczekiwane and (oczekiwany_slad is None or slad == oczekiwany_slad)

    zadane = []
    def zapytaj(atrybut, powod):
        zadane.append(atrybut)
        return wejscie[atrybut]
    wstecz = wnioskuj_wstecz(baza, "zwierze", {}, zapytaj, [])
    wstecz_ok = wstecz == oczekiwane and len(zadane) == len(set(zadane))

    status = "OK " if w_przod_ok and wstecz_ok else "BŁĄD"
    ok += w_przod_ok and wstecz_ok
    print(f"[{status}] {wejscie} -> w przód: {fakty.get('zwierze')}, wstecz: {wstecz}, pytań: {len(zadane)}")

print(f"\nZaliczone przypadki: {ok}/{len(PRZYPADKI)}")
print("\n=== Test konfliktu reguł ===")

baza_konflikt = deepcopy(baza)

wejscie = {
    "uczulenie": "nie",
    "czas_opieki": 90,
    "wielkosc_mieszkania": "duże",
    "kontakt": "bliski kontakt",
    "spacery": "tak"
}

# Wyszukanie reguły R24
r24 = next(r for r in baza_konflikt["reguly"] if r["id"] == "R24")

# Usunięcie warunku dotyczącego spacerów
r24["jesli"] = [
    warunek for warunek in r24["jesli"]
    if warunek[0] != "spacery"
]

# R22 przed R24
fakty, slad = wnioskuj_w_przod(baza_konflikt, wejscie)

print("R22 przed R24:", fakty.get("zwierze"))
print("Reguły:", " -> ".join(slad))

assert fakty.get("zwierze") == "pies"

# Przeniesienie R24 przed R22
baza_konflikt["reguly"].remove(r24)

indeks = next(
    i for i, r in enumerate(baza_konflikt["reguly"])
    if r["id"] == "R22"
)

baza_konflikt["reguly"].insert(indeks, r24)

fakty, slad = wnioskuj_w_przod(baza_konflikt, wejscie)

print("R24 przed R22:", fakty.get("zwierze"))
print("Reguły:", " -> ".join(slad))

assert fakty.get("zwierze") == "kot"

print("[OK] Test konfliktu reguł zaliczony")