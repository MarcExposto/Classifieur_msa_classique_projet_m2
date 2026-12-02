"""Experience E5 : courbe d'apprentissage des modeles simples.

On entraine M1 et M2 sur des sous-ensembles de plus en plus grands de l'entrainement
E1-B (meme nombre de passages par classe), avec la meme validation et le meme test.
Les sous-ensembles sont imbriques : le sous-ensemble de 250 contient celui de 100, etc.
Pour les petites tailles, le tirage est repete avec plusieurs graines.

Usage :
    python src/learning_curve.py
"""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from evaluate import bootstrap_auteurs, f1_score, mesures
from train_classic import VALEURS_C, charger, construire

TAILLES = [100, 250, 500, 1000, 3000, 10000]   # passages par classe ; + entrainement complet
GRAINES_PETITES_TAILLES = [42, 123, 2026]


def sous_ensemble(train, n, seed):
    """n passages par classe, en tirant les passages dans un ordre aleatoire fixe par graine
    (les sous-ensembles d'une meme graine sont donc imbriques)."""
    morceaux = []
    for _, g in train.groupby("label_auto"):
        ordre = g.sample(frac=1, random_state=seed)
        morceaux.append(ordre.head(n))
    return pd.concat(morceaux)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--passages", default="data/processed/passages.parquet")
    p.add_argument("--manifests", default="manifests")
    p.add_argument("--experience", default="E1B")
    p.add_argument("--modeles", nargs="+", default=["M1", "M2"])
    p.add_argument("--out", default="results/metrics/E5_classic.json")
    args = p.parse_args()

    passages = pd.read_parquet(args.passages, columns=["passage_id", "text_clean"])
    parts = charger(passages, Path(args.manifests), args.experience, "text_clean")
    tr, dev, te = parts["train"], parts["dev"], parts["test"]
    complet = int(tr["label_auto"].value_counts().min())
    tailles = [t for t in TAILLES if t < complet] + [complet]

    lignes = []
    for n in tailles:
        graines = GRAINES_PETITES_TAILLES if n <= 1000 else [42]
        for seed in graines:
            sub = sous_ensemble(tr, n, seed)
            for modele in args.modeles:
                scores_dev = {}
                for c in VALEURS_C:
                    pipe = construire(modele, c).fit(sub["texte"], sub["label_auto"])
                    scores_dev[c] = f1_score(dev["label_auto"], pipe.predict(dev["texte"]), average="macro")
                c = max(scores_dev, key=scores_dev.get)
                pipe = construire(modele, c).fit(sub["texte"], sub["label_auto"])
                pred = pipe.predict(te["texte"])
                r = mesures(te["label_auto"], pred)
                ic = bootstrap_auteurs(te["label_auto"], pred, te["author_id"], n_tirages=300)
                lignes.append({"modele": modele, "par_classe": n, "graine": seed, "C": c,
                               "auteurs_train": int(sub["author_id"].nunique()),
                               "f1_macro": r["f1_macro"], "ic95_bas": ic[0], "ic95_haut": ic[1]})
                print(f"{modele} n={n:>6} graine={seed:<5} auteurs={lignes[-1]['auteurs_train']:>5} "
                      f"F1={r['f1_macro']:.3f}", flush=True)

    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(lignes, f, ensure_ascii=False, indent=2, default=float)

    df = pd.DataFrame(lignes)
    print(df.groupby(["modele", "par_classe"])["f1_macro"].agg(["mean", "std"]).round(3))


if __name__ == "__main__":
    main()
