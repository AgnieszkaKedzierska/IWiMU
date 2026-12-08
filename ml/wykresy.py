import json
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from sklearn.metrics import auc, roc_curve

FOLDER = Path(__file__).resolve().parent
KLASA = "pies"


def wykres_glebokosci():
    tabela = pd.read_csv(FOLDER / "wyniki_cv.csv", encoding="utf-8-sig")
    wybor = json.loads((FOLDER / "wybor_modelu.json").read_text(encoding="utf-8"))
    min_lisc = int(wybor["najlepsze_parametry"]["drzewo__min_samples_leaf"])

    dane = tabela[tabela["min_samples_leaf"] == min_lisc].copy()
    kolejnosc = ["2", "3", "4", "5", "6", "8", "bez limitu"]
    dane["glebokosc_txt"] = dane["max_depth"].astype(str)
    dane["kolejnosc"] = dane["glebokosc_txt"].map(
        {wartosc: i for i, wartosc in enumerate(kolejnosc)}
    )
    dane = dane.sort_values("kolejnosc")
    if len(dane) != len(kolejnosc) or dane["kolejnosc"].isna().any():
        raise ValueError("Niekompletne wyniki głębokości w wyniki_cv.csv")

    x = range(len(dane))
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.plot(x, dane["f1_macro_trening"], marker="o", label="Trening")
    ax.errorbar(
        x, dane["f1_macro_cv_srednia"],
        yerr=dane["f1_macro_cv_sd"],
        marker="o", capsize=3, label="Walidacja CV (średnia ± SD)"
    )
    ax.set_xticks(list(x), dane["glebokosc_txt"])
    ax.set_ylim(0, 1.05)
    ax.set_xlabel("max_depth")
    ax.set_ylabel("Macro-F1")
    ax.set_title(f"Wpływ głębokości drzewa (min_samples_leaf={min_lisc})")
    ax.grid(alpha=0.25)
    ax.legend()
    fig.tight_layout()
    fig.savefig(FOLDER / "glebokosc.png", dpi=180)
    plt.close(fig)
    print("Zapisano ml/glebokosc.png")


def wykres_roc():
  
    dane = pd.read_csv(FOLDER / "predykcje_oof.csv", encoding="utf-8-sig")
    kolumna = f"p__{KLASA}"
    if kolumna not in dane.columns:
        raise ValueError(f"Brakuje kolumny {kolumna} w predykcje_oof.csv")

    y = (dane["zwierze_prawdziwe"] == KLASA).astype(int)
    if y.nunique() != 2:
        raise ValueError(f"Do ROC potrzeba klasy '{KLASA}' i innych klas")
    prawdopodobienstwo = pd.to_numeric(dane[kolumna], errors="raise")
    fpr, tpr, _ = roc_curve(y, prawdopodobienstwo)
    wynik_auc = float(auc(fpr, tpr))
    support = int(y.sum())

    fig, ax = plt.subplots(figsize=(6, 6))
    ax.plot(fpr, tpr, label=f"{KLASA} – AUC={wynik_auc:.3f}")
    ax.plot([0, 1], [0, 1], linestyle="--", label="Model losowy")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1.02)
    ax.set_xlabel("FPR – odsetek fałszywych alarmów")
    ax.set_ylabel("TPR – czułość")
    ax.set_title(f"ROC: {KLASA} vs pozostałe (OOF, support={support})")
    ax.legend(loc="lower right")
    ax.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(FOLDER / "roc_pies.png", dpi=180)
    plt.close(fig)

    opis = {
        "klasa_dodatnia": KLASA,
        "strategia": "one-vs-rest",
        "zbior": "trening Z4 – predykcje out-of-fold, 5 foldów",
        "support": support,
        "liczba_przypadkow_oof": len(dane),
        "auc": wynik_auc,
        "test_Z6": "nieużyty",
    }
    (FOLDER / "roc_pies.json").write_text(
        json.dumps(opis, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"ROC dla klasy '{KLASA}': AUC={wynik_auc:.4f}, support={support}")
    print("Zapisano ml/roc_pies.png i ml/roc_pies.json")


if __name__ == "__main__":
    wykres_glebokosci()
    wykres_roc()