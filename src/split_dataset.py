"""Plafond par auteur, dedoublonnage et partitions (E1).

- supprime les passages identiques (meme texte nettoye), toutes oeuvres confondues ;
- garde au plus N passages par auteur, repartis sur ses oeuvres ;
- E1-B : partition par auteur (70/15/15 des auteurs de chaque classe) ;
- equilibre les classes dans chaque partition (sous-echantillonnage de la classe majoritaire) ;
- E1-A : memes passages, memes tailles, repartis au hasard.

Usage :
    python src/split_dataset.py --passages data/processed/passages.parquet --out manifests
"""

import argparse
import hashlib
from pathlib import Path

import numpy as np
import pandas as pd

PARTITIONS = ("train", "dev", "test")


def dedoublonner(df):
    df = df.copy()
    df["hash"] = df["text_clean"].map(lambda t: hashlib.sha256(t.encode("utf-8")).hexdigest())
    avant = len(df)
    df = df.drop_duplicates("hash", keep="first")
    print(f"doublons exacts supprimes : {avant - len(df)}")
    return df


def plafonner(df, n, seed):
    """Au plus n passages par auteur, en tirant tour a tour dans chacune de ses oeuvres."""
    rng = np.random.default_rng(seed)
    gardes = []
    for _, g in df.groupby("author_id"):
        g = g.sample(frac=1, random_state=int(rng.integers(1 << 31)))
        g = g.assign(rang=g.groupby("work_id").cumcount()).sort_values("rang", kind="stable")
        gardes.append(g.head(n))
    return pd.concat(gardes).drop(columns="rang")


def partition_auteurs(df, parts, seed):
    rng = np.random.default_rng(seed)
    affectation = {}
    for _, g in df.groupby("label_auto"):
        auteurs = g["author_id"].unique()
        rng.shuffle(auteurs)
        n = len(auteurs)
        n_train = int(round(parts[0] * n))
        n_dev = int(round(parts[1] * n))
        for i, a in enumerate(auteurs):
            affectation[a] = "train" if i < n_train else "dev" if i < n_train + n_dev else "test"
    return df["author_id"].map(affectation)


def equilibrer(df, seed):
    """Meme nombre de passages par classe dans chaque partition."""
    morceaux = []
    for _, g in df.groupby("split"):
        n = g["label_auto"].value_counts().min()
        for _, gc in g.groupby("label_auto"):
            morceaux.append(gc.sample(n, random_state=seed))
    return pd.concat(morceaux)


def verifier(df, nom):
    for col in ("author_id", "work_id", "hash"):
        ens = {s: set(df.loc[df["split"] == s, col]) for s in PARTITIONS}
        for i, a in enumerate(PARTITIONS):
            for b in PARTITIONS[i + 1:]:
                commun = ens[a] & ens[b]
                if commun:
                    print(f"  [{nom}] {col} commun a {a} et {b} : {len(commun)}")
                    if col != "hash" and nom == "E1B":
                        raise SystemExit(f"fuite : {col} partage entre {a} et {b}")


def ecrire(df, out, nom):
    for s in PARTITIONS:
        part = df[df["split"] == s][["passage_id", "author_id", "work_id", "label_auto"]]
        part.to_csv(out / f"{nom}_{s}.csv", index=False)


def resume(df, nom):
    t = df.groupby(["split", "label_auto"]).agg(passages=("passage_id", "size"),
                                                 auteurs=("author_id", "nunique"))
    print(f"\n{nom}\n{t.unstack('label_auto')}")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--passages", default="data/processed/passages.parquet")
    p.add_argument("--works", default="manifests/works.csv")
    p.add_argument("--out", default="manifests")
    p.add_argument("--par-auteur", type=int, default=100)
    p.add_argument("--parts", type=float, nargs=3, default=(0.70, 0.15, 0.15))
    p.add_argument("--seed", type=int, default=42)
    args = p.parse_args()

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    df = pd.read_parquet(args.passages)
    # ne garder que les oeuvres encore retenues dans works.csv (exclusions ajoutees apres coup, D14)
    retenues = pd.read_csv(args.works)
    retenues = set(retenues.loc[retenues["label"].isin(["CA", "MSA"]), "version_uri"])
    avant = len(df)
    df = df[df["version_id"].isin(retenues)]
    print(f"Oeuvres exclues apres construction : {avant - len(df)} passages retires")
    df = dedoublonner(df)
    df = plafonner(df, args.par_auteur, args.seed)

    # E1-B : partition par auteur
    df["split"] = partition_auteurs(df, args.parts, args.seed)
    e1b = equilibrer(df, args.seed)
    verifier(e1b, "E1B")
    ecrire(e1b, out, "E1B")
    resume(e1b, "E1-B (par auteur)")

    # E1-A : memes passages, memes tailles par partition et par classe, tirage aleatoire
    rng = np.random.default_rng(args.seed)
    e1a = e1b.copy()
    for _, idx in e1a.groupby("label_auto").groups.items():
        splits = e1a.loc[idx, "split"].to_numpy().copy()
        rng.shuffle(splits)
        e1a.loc[idx, "split"] = splits
    verifier(e1a, "E1A")
    ecrire(e1a, out, "E1A")
    resume(e1a, "E1-A (aleatoire)")


if __name__ == "__main__":
    main()
