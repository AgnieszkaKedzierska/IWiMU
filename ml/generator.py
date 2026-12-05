import argparse
import csv
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'ml'
sys.path.insert(0, str(ROOT / 'se'))
from silnik import wczytaj_baze, wnioskuj_w_przod


def generuj(n=500, seed=42):
    baza = wczytaj_baze(ROOT / 'wiedza' / 'moja_dziedzina.json')
    atrybuty = baza['atrybuty']
    wejscia = [key for key, spec in atrybuty.items() if spec['typ'] in ('liczba', 'wybor')]
    rng = np.random.default_rng(seed)
    dane, luki = [], []

    for indeks in range(n):
        odpowiedzi = {}
        for nazwa in wejscia:
            spec = atrybuty[nazwa]

            if spec['typ'] == 'liczba':
                dol, gora = spec['zakres']
                odpowiedzi[nazwa] = int(rng.integers(dol, gora + 1))
            else:
                odpowiedzi[nazwa] = str(rng.choice(spec['wartosci']))

        fakty, _ = wnioskuj_w_przod(baza, odpowiedzi)
        etykieta = fakty.get(baza['cel'])

        if etykieta is None:
            luki.append({'sample_id': indeks, **odpowiedzi})
            continue

        dane.append({
            'sample_id': indeks,
            **odpowiedzi,
            baza['cel']: etykieta,
            'label_source': 'rule_engine'
        })

    pola = ['sample_id', *wejscia, baza['cel'], 'label_source']

    with (OUT / 'dane.csv').open('w', encoding='utf-8-sig', newline='') as plik:
        writer = csv.DictWriter(plik, fieldnames=pola)
        writer.writeheader()
        writer.writerows(dane)

    (OUT / 'luki.json').write_text(json.dumps({
        'liczba_luk': len(luki),
        'przypadki': luki,
        'opis': 'Przypadki, którym silnik nie nadał etykiety; nie trafiają do CSV.'
    }, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

    licznik = Counter(row[baza['cel']] for row in dane)
    unikalne = len({tuple(row[k] for k in wejscia) for row in dane})

    metadane = {
        'nazwa': baza['nazwa'],
        'generator': 'ml/generator.py',
        'seed': seed,
        'n_losowan': n,
        'n_zapisanych': len(dane),
        'n_luk': len(luki),
        'liczba_unikalnych_wejsc': unikalne,
        'liczba_powtorzen': len(dane) - unikalne,
        'etykieta': baza['cel'],
        'wejscia_X': wejscia,
        'niedozwolone_w_X': [
            'sample_id',
            'label_source',
            *[a for a, o in atrybuty.items() if o['typ'] == 'wniosek']
        ],
        'szum_etykiet': 0.0,
        'liczba_regul': len(baza['reguly']),
        'etykiety_z': 'wynik wnioskowania w przód (nie opinia eksperta)',
        'liczebnosci_klas': dict(sorted(licznik.items()))
    }

    (OUT / 'metadane.json').write_text(
        json.dumps(metadane, ensure_ascii=False, indent=2) + '\n',
        encoding='utf-8'
    )

    print(f'Wygenerowano {len(dane)} wierszy, unikalne wejścia: {unikalne}, luki: {len(luki)}')

    for nazwa, liczba in sorted(licznik.items()):
        print(f'  {nazwa}: {liczba}')

    unikalne_na_klase = Counter()
    widziane = set()

    for row in dane:
        klucz = tuple(row[k] for k in wejscia)
        if klucz not in widziane:
            widziane.add(klucz)
            unikalne_na_klase[row[baza['cel']]] += 1

    if len(licznik) < 5 or min(unikalne_na_klase.values()) < 10:
        raise RuntimeError(
            'Za mało klas / niezależnych przykładów! Zwiększ --n lub zmień losowanie.'
        )

    return metadane


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--n', type=int, default=500)
    parser.add_argument('--seed', type=int, default=42)
    args = parser.parse_args()
    generuj(args.n, args.seed)

