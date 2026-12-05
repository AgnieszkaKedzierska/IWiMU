import csv
import json
from pathlib import Path
from collections import Counter

from sklearn.model_selection import StratifiedGroupKFold

FOLDER = Path(__file__).resolve().parent

with (FOLDER / "dane.csv").open("r", encoding="utf-8-sig", newline="") as plik:
    dane = list(csv.DictReader(plik))

CECHY = [
    "uczulenie",
    "czas_opieki",
    "wielkosc_mieszkania",
    "kontakt",
    "spacery"
]

etykiety = [wiersz["zwierze"] for wiersz in dane]

numery_grup = {}
grupy = []

for wiersz in dane:
    wejscie = tuple(wiersz[cecha] for cecha in CECHY)

    if wejscie not in numery_grup:
        numery_grup[wejscie] = len(numery_grup)

    grupy.append(numery_grup[wejscie])

podzial = StratifiedGroupKFold(
    n_splits=5,
    shuffle=True,
    random_state=42
)

indeksy_trening, indeksy_test = next(
    podzial.split(
        [[0]] * len(dane),
        etykiety,
        grupy
    )
)

grupy_trening = {grupy[i] for i in indeksy_trening}
grupy_test = {grupy[i] for i in indeksy_test}

assert grupy_trening.isdisjoint(grupy_test), "Wykryto przeciek danych!"

klasy_trening = Counter(etykiety[i] for i in indeksy_trening)
klasy_test = Counter(etykiety[i] for i in indeksy_test)

wszystkie_klasy = set(etykiety)

if set(klasy_trening) != wszystkie_klasy or set(klasy_test) != wszystkie_klasy:
    raise RuntimeError("Nie wszystkie klasy są reprezentowane w obu zbiorach!")

identyfikatory_test = sorted(
    int(dane[i]["sample_id"]) for i in indeksy_test
)

wynik = {
    "metoda": "StratifiedGroupKFold",
    "seed": 42,
    "n_splits": 5,
    "liczba_trening": len(indeksy_trening),
    "liczba_test": len(indeksy_test),
    "test_sample_ids": identyfikatory_test
}

with (FOLDER / "podzial.json").open("w", encoding="utf-8") as plik:
    json.dump(wynik, plik, ensure_ascii=False, indent=2)

print("Podział danych zakończony.")
print("Trening:", len(indeksy_trening))
print("Test:", len(indeksy_test))
print("Unikalnych grup:", len(numery_grup))
print("Klasy w treningu:", len(klasy_trening))
print("Klasy w teście:", len(klasy_test))
print("Przeciek danych: NIE")
print("Zapisano ml/podzial.json")
