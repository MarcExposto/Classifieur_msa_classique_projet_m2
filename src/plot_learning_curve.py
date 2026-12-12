"""Figure de la courbe d'apprentissage (experience E5).

Usage :
    python src/plot_learning_curve.py --entree results/metrics/E5_classic.json --sortie results/figures/E5_courbe.png
    python src/plot_learning_curve.py --entree results/metrics/E5_classic.json results/metrics/E5_bert_M3.json \
        results/metrics/E5_bert_M4.json --sortie results/figures/E5_courbe_bert.png
"""

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

NOMS = {"M1": "M1 : caractères + SVM", "M2": "M2 : mots + régression logistique",
        "M3": "M3 : CAMeLBERT-MSA", "M4": "M4 : CAMeLBERT-CA"}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--entree", nargs="+", default=["results/metrics/E5_classic.json"])
    p.add_argument("--sortie", default="results/figures/E5_courbe.png")
    args = p.parse_args()

    df = pd.concat([pd.DataFrame(json.load(open(e, encoding="utf-8"))) for e in args.entree])
    fig, ax = plt.subplots(figsize=(7, 4.2))
    for modele, g in df.groupby("modele"):
        s = g.groupby("par_classe")["f1_macro"].agg(["mean", "min", "max"])
        ax.plot(s.index, s["mean"], marker="o", label=NOMS.get(modele, modele))
        ax.fill_between(s.index, s["min"], s["max"], alpha=0.2)
    ax.axhline(0.5, color="grey", linestyle="--", linewidth=1, label="hasard")
    ax.set_xscale("log")
    ax.set_xlabel("Passages d'entraînement par classe (échelle logarithmique)")
    ax.set_ylabel("F1 macro sur le test (E1-B)")
    ax.set_ylim(0.45, 0.95)
    ax.grid(alpha=0.3)
    ax.legend(loc="lower right")
    fig.tight_layout()
    Path(args.sortie).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.sortie, dpi=200)


if __name__ == "__main__":
    main()
