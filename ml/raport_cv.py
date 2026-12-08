import json
from pathlib import Path

import joblib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
)
from sklearn.model_selection import StratifiedGroupKFold

FOLDER = Path(__file__).resolve().parent
CECHY = ["uczulenie", "czas_opieki", "wielkosc_mieszkania", "kontakt", "spacery"]
SEED = 42


def main():
    dane = pd.read_csv(FOLDER / "dane.csv", encoding="utf-8-sig")
    podzial = json.loads((FOLDER / "podzial.json").read_text(encoding="utf-8"))

    # Wykorzystujemy wyłącznie rekordy treningowe. Test pozostaje do Z6.
    if "train_ids" in podzial:
        trening = dane[dane["sample_id"].isin(podzial["train_ids"])].copy()
        if len(trening) != len(podzial["train_ids"]):
            raise ValueError("Nie wszystkie train_ids występują w dane.csv")
    else:
        ids_test = podzial.get("test_sample_ids", podzial.get("test_ids"))
        if ids_test is None:
            raise ValueError("Brak train_ids lub test_ids w podzial.json")
        trening = dane[~dane["sample_id"].isin(ids_test)].copy()

    trening = trening.reset_index(drop=True)
    if trening.empty:
        raise ValueError("Brak danych treningowych")

    X = trening[CECHY]
    y = trening["zwierze"]
    grupy = pd.util.hash_pandas_object(X, index=False).to_numpy()

    wzorzec = joblib.load(FOLDER / "model.joblib")
    klasy = [str(nazwa) for nazwa in wzorzec.classes_]
    prawdopodobienstwa = np.zeros((len(trening), len(klasy)), dtype=float)
    predykcje = pd.Series(index=trening.index, dtype="object")

    cv = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=SEED)
    for numer, (idx_uczenie, idx_walidacja) in enumerate(cv.split(X, y, groups=grupy), 1):
        if not set(grupy[idx_uczenie]).isdisjoint(set(grupy[idx_walidacja])):
            raise RuntimeError("Identyczne wejścia znalazły się w obu częściach foldu")

        model = clone(wzorzec)
        model.fit(X.iloc[idx_uczenie], y.iloc[idx_uczenie])
        predykcje.iloc[idx_walidacja] = model.predict(X.iloc[idx_walidacja])
        proba_foldu = model.predict_proba(X.iloc[idx_walidacja])
        for j, klasa in enumerate(model.classes_):
            prawdopodobienstwa[idx_walidacja, klasy.index(str(klasa))] = proba_foldu[:, j]
        print(f"Fold {numer}: walidacja = {len(idx_walidacja)} przypadków")

    if predykcje.isna().any():
        raise RuntimeError("Nie każdy przypadek otrzymał predykcję out-of-fold")

    raport = classification_report(
        y, predykcje, labels=klasy, output_dict=True, zero_division=0
    )
    tabela = pd.DataFrame([
        {
            "klasa": klasa,
            "precision": raport[klasa]["precision"],
            "recall": raport[klasa]["recall"],
            "f1": raport[klasa]["f1-score"],
            "support": int(raport[klasa]["support"]),
        }
        for klasa in klasy
    ])
    tabela.to_csv(FOLDER / "raport_klas.csv", index=False, encoding="utf-8-sig", float_format="%.6f")

    cm = confusion_matrix(y, predykcje, labels=klasy)
    pd.DataFrame(cm, index=klasy, columns=klasy).to_csv(
        FOLDER / "macierz_pomylek.csv", encoding="utf-8-sig", index_label="prawdziwa_klasa"
    )

    fig, ax = plt.subplots(figsize=(11, 9))
    img = ax.imshow(cm, cmap="Blues")
    fig.colorbar(img, ax=ax)
    ax.set_xticks(range(len(klasy)), labels=klasy, rotation=45, ha="right")
    ax.set_yticks(range(len(klasy)), labels=klasy)
    ax.set_xlabel("Przewidziana klasa")
    ax.set_ylabel("Prawdziwa klasa")
    ax.set_title("Macierz pomyłek – walidacja out-of-fold (Z5)")
    for i in range(len(klasy)):
        for j in range(len(klasy)):
            ax.text(j, i, str(cm[i, j]), ha="center", va="center", fontsize=8)
    fig.tight_layout()
    fig.savefig(FOLDER / "macierz_pomylek.png", dpi=160)
    plt.close(fig)

    pred_oof = pd.DataFrame({
        "sample_id": trening["sample_id"],
        "zwierze_prawdziwe": y,
        "zwierze_przewidziane": predykcje,
    })
    for i, klasa in enumerate(klasy):
        pred_oof[f"p__{klasa}"] = prawdopodobienstwa[:, i]
    pred_oof.to_csv(FOLDER / "predykcje_oof.csv", index=False, encoding="utf-8-sig")

    podsumowanie = {
        "zbior": "wyłącznie trening z Z4, out-of-fold (5 foldów)",
        "accuracy": float(accuracy_score(y, predykcje)),
        "macro_f1": float(f1_score(y, predykcje, average="macro")),
        "balanced_accuracy": float(balanced_accuracy_score(y, predykcje)),
        "liczba_przypadkow": len(trening),
        "klasy": klasy
    }
    (FOLDER / "wyniki_oof.json").write_text(
        json.dumps(podsumowanie, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    print("\n=== METRYKI OUT-OF-FOLD (TYLKO TRENING) ===")
    print(f"Accuracy:          {podsumowanie['accuracy']:.4f}")
    print(f"Macro-F1:          {podsumowanie['macro_f1']:.4f}")
    print(f"Balanced accuracy: {podsumowanie['balanced_accuracy']:.4f}")
    print("\n", tabela.to_string(index=False))
    print("\nZapisano: raport_klas.csv, macierz_pomylek.csv, macierz_pomylek.png,")
    print("          predykcje_oof.csv, wyniki_oof.json")


if __name__ == "__main__":
    main()