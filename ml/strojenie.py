import json
from pathlib import Path

import joblib
import pandas as pd
from sklearn.base import clone
from sklearn.compose import ColumnTransformer
from sklearn.model_selection import GridSearchCV, StratifiedGroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
from sklearn.tree import DecisionTreeClassifier

FOLDER = Path(__file__).resolve().parent
CECHY = ["uczulenie", "czas_opieki", "wielkosc_mieszkania", "kontakt", "spacery"]
SYMBOLICZNE = ["uczulenie", "wielkosc_mieszkania", "kontakt", "spacery"]
ETYKIETA = "zwierze"
SEED = 42


def wczytaj_trening():
    """Zwróć wyłącznie zbiór treningowy, bez oceniania odłożonego testu."""
    dane = pd.read_csv(FOLDER / "dane.csv", encoding="utf-8-sig")
    podzial = json.loads((FOLDER / "podzial.json").read_text(encoding="utf-8"))

    if "sample_id" not in dane.columns:
        raise ValueError("W dane.csv brakuje kolumny sample_id")
    if dane["sample_id"].duplicated().any():
        raise ValueError("sample_id musi być unikalny")

    if "train_ids" in podzial:
        trening = dane[dane["sample_id"].isin(podzial["train_ids"])].copy()
        if len(trening) != len(podzial["train_ids"]):
            raise ValueError("Nie wszystkie identyfikatory train_ids są w dane.csv")
    else:
        ids_test = podzial.get("test_sample_ids", podzial.get("test_ids"))
        if ids_test is None:
            raise ValueError("podzial.json musi zawierać train_ids albo test_sample_ids/test_ids")
        trening = dane[~dane["sample_id"].isin(ids_test)].copy()

    if trening.empty:
        raise ValueError("Brak danych treningowych")
    if trening[CECHY + [ETYKIETA]].isna().any().any():
        raise ValueError("Dane treningowe mają puste wartości")

    return trening


def wykonaj_strojenie():
    trening = wczytaj_trening()
    X = trening[CECHY]
    y = trening[ETYKIETA]

   
    grupy = pd.util.hash_pandas_object(X, index=False).to_numpy()
    cv = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=SEED)

    kodowanie = ColumnTransformer(
        [("sym", OneHotEncoder(handle_unknown="ignore"), SYMBOLICZNE)],
        remainder="passthrough",
    )
    model = Pipeline([
        ("kod", kodowanie),
        ("drzewo", DecisionTreeClassifier(criterion="gini", random_state=SEED)),
    ])

    siatka = {
        "drzewo__max_depth": [2, 3, 4, 5, 6, 8, None],
        "drzewo__min_samples_leaf": [1, 5, 10],
    }
    szukaj = GridSearchCV(
        estimator=model,
        param_grid=siatka,
        scoring="f1_macro",
        cv=cv,
        return_train_score=True,
        refit=False,  
        n_jobs=1,
        error_score="raise",
    )
    szukaj.fit(X, y, groups=grupy)

   
    wyniki = pd.DataFrame(szukaj.cv_results_)
    tabela = pd.DataFrame({
        "max_depth": wyniki["param_drzewo__max_depth"].map(
            lambda x: "bez limitu" if x is None else int(x)
        ),
        "min_samples_leaf": wyniki["param_drzewo__min_samples_leaf"].astype(int),
        "f1_macro_trening": wyniki["mean_train_score"],
        "f1_macro_cv_srednia": wyniki["mean_test_score"],
        "f1_macro_cv_sd": wyniki["std_test_score"],
        "miejsce_cv": wyniki["rank_test_score"].astype(int),
    })
    tabela.to_csv(FOLDER / "wyniki_cv.csv", sep=",", encoding="utf-8-sig", index=False,
                 float_format="%.6f")

    
    najlepszy_wynik = float(wyniki["mean_test_score"].max())
    kandydaci = wyniki.index[
        (wyniki["mean_test_score"] - najlepszy_wynik).abs() <= 1e-12
    ]
    wybor = []
    for i in kandydaci:
        parametry = wyniki.loc[i, "params"]
        kandydat = clone(model).set_params(**parametry)
        kandydat.fit(X, y)
        drzewo = kandydat.named_steps["drzewo"]
        wybor.append((drzewo.get_n_leaves(), drzewo.get_depth(), int(i), kandydat))

    liczba_lisci, glebokosc, indeks, model_koncowy = min(
        wybor, key=lambda x: (x[0], x[1], x[2])
    )
    parametry = wyniki.loc[indeks, "params"]

    joblib.dump(model_koncowy, FOLDER / "model.joblib")

    klasy = [str(klasa) for klasa in model_koncowy.classes_]
    (FOLDER / "klasy.json").write_text(
        json.dumps(klasy, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8"
    )

    opis = {
        "metryka_wyboru": "f1_macro",
        "metoda_cv": "StratifiedGroupKFold",
        "n_splits": 5,
        "seed": SEED,
        "liczba_kombinacji": len(tabela),
        "liczba_przypadkow_treningowych": len(trening),
        "liczba_unikalnych_grup_treningowych": len(set(grupy)),
        "najlepsze_parametry": parametry,
        "f1_macro_cv_srednia": float(wyniki.loc[indeks, "mean_test_score"]),
        "f1_macro_cv_sd": float(wyniki.loc[indeks, "std_test_score"]),
        "glebokosc_drzewa": int(glebokosc),
        "liczba_lisci": int(liczba_lisci),
        "klasy": klasy
    }

    (FOLDER / "wybor_modelu.json").write_text(
        json.dumps(opis, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8"
    )

    print("Sprawdzono ustawień:", len(tabela))
    print("Wiersze treningowe:", len(trening),
          "| unikalne grupy:", len(set(grupy)))
    print("Najlepsze parametry:", parametry)
    print(
        f"Macro-F1 (CV): {opis['f1_macro_cv_srednia']:.4f} "
        f"± {opis['f1_macro_cv_sd']:.4f}"
    )
    print("Głębokość:", glebokosc, "| liście:", liczba_lisci)
    print("Zapisano: wyniki_cv.csv, model.joblib, klasy.json, wybor_modelu.json")


if __name__ == "__main__":
    wykonaj_strojenie()

