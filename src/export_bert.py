"""Prepare les donnees des modeles CAMeLBERT (M3, M4), entraines sur Colab.

Colab n'a pas acces au fichier des passages (200 000 passages, licence OpenITI) :
on en extrait seulement les passages utiles, dans un fichier a deposer sur son Drive
(a ne pas publier) :
- les partitions E1-B (entrainement, validation, test), avec le genre de chaque passage ;
- les partitions de l'experience E3 pour chaque genre retenu, construites exactement
  comme dans experience_genre.py (memes etapes, meme graine).

Usage :
    python src/export_bert.py
"""

import argparse
import json
from pathlib import Path

import pandas as pd

from experience_genre import equilibre, partitions_par_genre, table_genres
from train_classic import charger


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--passages", default="data/processed/passages.parquet")
    p.add_argument("--manifests", default="manifests")
    p.add_argument("--works", default="manifests/works.csv")
    p.add_argument("--annotations", default="annotations/genres_msa.csv")
    p.add_argument("--e3", default="results/metrics/E3_genre_M1.json", help="pour la liste des genres retenus")
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--out", default="data/processed/donnees_bert.parquet")
    args = p.parse_args()

    genres = table_genres(args.works, args.annotations, lettres=True)
    retenus = json.load(open(args.e3, encoding="utf-8"))["genres_retenus"]
    colonnes = ["passage_id", "author_id", "label_auto", "texte", "jeu", "split", "genre"]

    passages = pd.read_parquet(args.passages, columns=["passage_id", "version_id", "work_id",
                                                       "author_id", "label_auto", "text_clean"])
    morceaux = []

    # E1-B
    for s, m in charger(passages, Path(args.manifests), "E1B", "text_clean").items():
        m["jeu"], m["split"] = "E1B", s
        m["genre"] = m["passage_id"].str.split("#").str[0].map(genres)
        morceaux.append(m[colonnes])

    # E3 : memes partitions que experience_genre.py, equilibrees dans chaque genre
    parts = partitions_par_genre(passages, args.works, genres, args.seed)
    for s, m in parts.items():
        for g in retenus:
            sous = equilibre(m[m["genre"] == g], 10**9, args.seed)
            morceaux.append(sous.assign(jeu="E3", split=s)[colonnes])

    out = pd.concat(morceaux, ignore_index=True)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    out.to_parquet(args.out, index=False)
    print(out.groupby(["jeu", "split", "label_auto"]).size().unstack())
    print(out[out["jeu"] == "E3"].groupby(["split", "genre"]).size().unstack())
    print(f"{args.out} : {len(out)} lignes, {Path(args.out).stat().st_size / 1e6:.0f} Mo")


if __name__ == "__main__":
    main()
