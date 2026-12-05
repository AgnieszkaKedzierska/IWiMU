import json
from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt

from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
from sklearn.tree import DecisionTreeClassifier, export_text, plot_tree



FOLDER = Path(__file__).resolve().parent


dane = pd.read_csv(FOLDER / "dane.csv", encoding="utf-8-sig")

with (FOLDER / "podzial.json").open("r", encoding="utf-8") as plik:
    podzial = json.load(plik)


test_ids = set(podzial["test_sample_ids"])


trening = dane[~dane["sample_id"].isin(test_ids)].copy()


CECHY = [
    "uczulenie",
    "czas_opieki",
    "wielkosc_mieszkania",
    "kontakt",
    "spacery"
]

# Cechy kategoryczne
SYMB = [
    "uczulenie",
    "wielkosc_mieszkania",
    "kontakt",
    "spacery"
]

X_train = trening[CECHY]
y_train = trening["zwierze"]


kod = ColumnTransformer(
    [("sym", OneHotEncoder(handle_unknown="ignore"), SYMB)],
    remainder="passthrough"
)


model = Pipeline([
    ("kod", kod),
    ("drzewo", DecisionTreeClassifier(
        max_depth=4,
        random_state=42
    ))
])


model.fit(X_train, y_train)


drzewo = model.named_steps["drzewo"]
nazwy_cech = list(model.named_steps["kod"].get_feature_names_out())


reguly = export_text(
    drzewo,
    feature_names=nazwy_cech
)

print("\n=== REGUŁY DRZEWA ===")
print(reguly)


(FOLDER / "reguly_drzewa.txt").write_text(
    reguly,
    encoding="utf-8"
)


plt.figure(figsize=(26, 15))

plot_tree(
    drzewo,
    feature_names=nazwy_cech,
    class_names=list(drzewo.classes_),
    filled=True,
    rounded=True,
    fontsize=8
)

plt.savefig(
    FOLDER / "drzewo.png",
    dpi=180,
    bbox_inches="tight"
)

plt.close()

print("\n=== PODSUMOWANIE ===")
print("Liczba przypadków treningowych:", len(trening))
print("Liczba klas:", y_train.nunique())
print("Głębokość drzewa:", drzewo.get_depth())
print("Liczba liści:", drzewo.get_n_leaves())
print("Zapisano reguly_drzewa.txt oraz drzewo.png")
print("Zbiór testowy pozostaje odłożony do Z6.")
