"""Quasi-doublons entre l'entrainement et le test (limite 1.6).

Seuls les doublons exacts sont retires (D10). Un meme texte (un hadith, une citation)
peut se trouver avec de legeres variantes chez plusieurs auteurs, donc dans
l'entrainement et dans le test. Pour chaque passage de test E1-B, on mesure la part de
ses 8-grammes de mots deja presents dans les passages d'entrainement (meme mesure
que pour KSUCCA, D15), puis on recalcule le F1 macro sans les passages les plus
proches de l'entrainement.

Usage :
    python src/quasi_doublons.py --modeles M1 M2 M3 M4
"""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from evaluate import bootstrap_auteurs, mesures
from external_test import ngrammes, part_deja_vue
from train_classic import charger

SEUILS = [0.2, 0.5, 0.8]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--passages", default="data/processed/passages.parquet")
    p.add_argument("--manifests", default="manifests")
    p.add_argument("--modeles", nargs="+", default=["M1", "M2", "M3", "M4"])
    p.add_argument("--out", default="results")
    args = p.parse_args()

    passages = pd.read_parquet(args.passages, columns=["passage_id", "text_clean"])
    parts = charger(passages, Path(args.manifests), "E1B", "text_clean")
    vus = set()
    for t in parts["train"]["texte"]:
        vus |= ngrammes(t)
    te = parts["test"].copy()
    te["deja_vu"] = part_deja_vue(te["texte"], vus)

    res = {"repartition": {}, "modeles": {}}
    for classe, g in te.groupby("label_auto"):
        res["repartition"][classe] = {
            "moyenne": float(g.deja_vu.mean()),
            **{f"part_au_dessus_de_{s}": float((g.deja_vu > s).mean()) for s in SEUILS},
            **{f"n_au_dessus_de_{s}": int((g.deja_vu > s).sum()) for s in SEUILS},
        }
        print(classe, {k: round(v, 4) for k, v in res["repartition"][classe].items()})

    for m in args.modeles:
        chemin = Path(args.out) / "predictions" / f"E1B_{m}.csv"
        if not chemin.exists():
            print(f"{m} : pas de predictions, saute")
            continue
        pred = pd.read_csv(chemin)[["passage_id", "pred"]]
        d = te.merge(pred, on="passage_id")
        d["bon"] = d["label_auto"] == d["pred"]
        r = {"tous": {"f1_macro": mesures(d["label_auto"], d["pred"])["f1_macro"]}}
        for s in SEUILS:
            proche = d.deja_vu > s
            garde = d[~proche]
            # on garde les classes equilibrees : meme nombre de passages retires dans chaque classe
            n = garde["label_auto"].value_counts().min()
            garde = garde.groupby("label_auto", group_keys=False).sample(n=n, random_state=42)
            r[f"sans_proches_{s}"] = {
                "n_par_classe": int(n),
                "f1_macro": mesures(garde["label_auto"], garde["pred"])["f1_macro"],
                "ic95": bootstrap_auteurs(garde["label_auto"], garde["pred"], garde["author_id"]),
                "exactitude_proches": float(d.loc[proche, "bon"].mean()) if proche.any() else None,
                "exactitude_autres": float(d.loc[~proche, "bon"].mean()),
            }
        res["modeles"][m] = r
        print(m, "tous", round(r["tous"]["f1_macro"], 3),
              {s: (round(r[f'sans_proches_{s}']['f1_macro'], 3),
                   None if r[f'sans_proches_{s}']['exactitude_proches'] is None else round(r[f'sans_proches_{s}']['exactitude_proches'], 3))
               for s in SEUILS})

    with open(Path(args.out) / "metrics" / "E1B_quasi_doublons.json", "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
