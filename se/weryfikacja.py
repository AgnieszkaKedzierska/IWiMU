"""Weryfikacja bazy wiedzy (odpowiednik programu Cake z pakietu SPHINX) — do uzupełnienia na spotkaniu 3.
Uruchom: python se/weryfikacja.py wiedza/kawa_z_bledami.json
"""
import sys
from pathlib import Path

from silnik import OPERATORY, wczytaj_baze


def weryfikuj(baza):
    """Zwraca listę (poziom, komunikat); poziom to 'BŁĄD' albo 'UWAGA'."""
    raport = []
    atrybuty = baza["atrybuty"]
    reguly = baza["reguly"]

    # Test 1 (gotowy): powtórzone identyfikatory reguł
    ids = [r["id"] for r in reguly]
    for id_ in sorted({i for i in ids if ids.count(i) > 1}):
        raport.append(("BŁĄD", f"Powtórzony identyfikator reguły {id_}"))

    # Test 2 (gotowy): niezadeklarowane atrybuty i nieznane operatory w warunkach
    for r in reguly:
        for atr, op, wart in r["jesli"]:
            if atr not in atrybuty:
                raport.append(("BŁĄD", f"{r['id']}: niezadeklarowany atrybut '{atr}'"))
            if op not in OPERATORY:
                raport.append(("BŁĄD", f"{r['id']}: nieznany operator '{op}'"))

    # TODO 3: wartości spoza dziedziny — dla atrybutów z listą "wartosci"
    #         sprawdź warunki z operatorem == lub != (BŁĄD).

    for r in reguly:
        for atr, op, wart in r["jesli"]:
            if atr in atrybuty and op in ("==", "!="):
                dozwolone = atrybuty[atr].get("wartosci")

                if dozwolone is not None and wart not in dozwolone:
                    raport.append((
                        "BŁĄD",
                        f"{r['id']}: wartość '{wart}' spoza dziedziny '{atr}'"
                    ))

    # TODO 4: nieużywane atrybuty wejściowe (typ inny niż "wniosek", nieobecne w żadnym warunku)
    #         oraz nieużywane wartości atrybutów typu "wybor" (UWAGA).

    # TODO 4: nieużywane atrybuty i wartości
    uzyte_atrybuty = set()
    uzyte_wartosci = set()

    for r in reguly:
        for atr, op, wart in r["jesli"]:
            uzyte_atrybuty.add(atr)

            if op in ("==", "!="):
                uzyte_wartosci.add((atr, wart))

    for atr, opis in atrybuty.items():
        if opis["typ"] != "wniosek" and atr not in uzyte_atrybuty:
            raport.append((
                "UWAGA",
                f"Atrybut '{atr}' nie jest używany w żadnej regule"
            ))

        if opis["typ"] == "wybor":
            for wart in opis.get("wartosci", []):
                if (atr, wart) not in uzyte_wartosci:
                    raport.append((
                        "UWAGA",
                        f"Wartość '{wart}' atrybutu '{atr}' nieużywana"
                    ))

    # TODO 5: warunek niemożliwy do spełnienia — warunek atr == wart, gdzie atr jest typu "wniosek",
    #         a żadna reguła nie ma wniosku ["atr", "wart"] (BŁĄD).

    # TODO 5: warunki niemożliwe do spełnienia
    wytwarzane = {tuple(r["to"]) for r in reguly}

    for r in reguly:
        for atr, op, wart in r["jesli"]:
            if atr in atrybuty and atrybuty[atr]["typ"] == "wniosek":
                if op == "==" and (atr, wart) not in wytwarzane:
                    raport.append((
                        "BŁĄD",
                        f"{r['id']}: warunek {atr} == '{wart}' nigdy niespełniony"
                    ))

    # TODO 6: porównaj każdą parę reguł (warunki zamień na zbiory krotek: {tuple(w) for w in r["jesli"]}):
    #   - te same warunki i ten sam wniosek       -> duplikat (UWAGA)
    #   - te same warunki, inna wartość wniosku   -> sprzeczność (BŁĄD)
    #   - ten sam wniosek, warunki A ⊂ warunki B  -> B jest pochłaniana przez A (UWAGA)

    # Duplikaty, sprzeczności i pochłanianie
    for i, r1 in enumerate(reguly):
        warunki1 = {tuple(w) for w in r1["jesli"]}
        wniosek1 = tuple(r1["to"])

        for r2 in reguly[i + 1:]:
            warunki2 = {tuple(w) for w in r2["jesli"]}
            wniosek2 = tuple(r2["to"])

            # Identyczne warunki
            if warunki1 == warunki2:
                if wniosek1 == wniosek2:
                    raport.append((
                        "UWAGA",
                        f"{r1['id']} i {r2['id']} są identyczne (duplikat)"
                    ))

                elif wniosek1[0] == wniosek2[0]:
                    raport.append((
                        "BŁĄD",
                        f"{r1['id']} i {r2['id']} są sprzeczne: te same warunki"
                    ))

            # Pochłanianie reguł
            elif wniosek1 == wniosek2:
                if warunki1 < warunki2:
                    raport.append((
                        "UWAGA",
                        f"{r2['id']} jest pochłaniana przez {r1['id']}"
                    ))

                elif warunki2 < warunki1:
                    raport.append((
                        "UWAGA",
                        f"{r1['id']} jest pochłaniana przez {r2['id']}"
                    ))

    # TODO 7: cel główny baza["cel"] musi być wnioskiem co najmniej jednej reguły (BŁĄD).
    cel = baza["cel"]

    if not any(r["to"][0] == cel for r in reguly):
        raport.append((
            "BŁĄD",
            f"Cel główny '{cel}' jest nieosiągalny"
        ))
    return raport


if __name__ == "__main__":
    plik = sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parent.parent / "wiedza" / "moja_dziedzina.json"
    wyniki = weryfikuj(wczytaj_baze(plik))
    if not wyniki:
        print("Baza wiedzy nie zawiera wykrytych problemów.")
    for poziom, komunikat in wyniki:
        print(f"[{poziom}] {komunikat}")
    print(f"\nZnaleziono problemów: {len(wyniki)}")
