"""Audit des metadonnees OpenITI : volume disponible par classe (CA / transition / MSA).

Usage :
    python src/audit_corpus.py --meta data/raw/OpenITI_metadata_2025-1-9_pri.tsv --out results/audit
"""

import argparse
from pathlib import Path

import pandas as pd

SEUIL_CA = 1200   # auteur mort avant 1200 H -> CA
SEUIL_MSA = 1350  # auteur mort apres 1350 H -> MSA


def classe(date):
    if pd.isna(date):
        return "INDET"
    if date < SEUIL_CA:
        return "CA"
    if date > SEUIL_MSA:
        return "MSA"
    return "TRANSITION"


def charger(chemin):
    df = pd.read_csv(chemin, sep="\t", dtype=str, keep_default_na=False)
    df["date"] = pd.to_numeric(df["date"].replace("", None), errors="coerce")
    df["tok_length"] = pd.to_numeric(df["tok_length"], errors="coerce").fillna(0).astype(int)
    df["author_id"] = df["version_uri"].str.split(".").str[0]
    df["ocr"] = df["uncorrected_OCR"].str.lower() == "true"
    df = df[df["language"] == "ara"].copy()
    df["classe"] = df["date"].apply(classe)
    return df


def resume_par_classe(df):
    lignes = []
    for c, g in df.groupby("classe"):
        mots_auteur = g.groupby("author_id")["tok_length"].sum().sort_values(ascending=False)
        lignes.append({
            "classe": c,
            "auteurs": g["author_id"].nunique(),
            "oeuvres": g["book"].nunique(),
            "versions": len(g),
            "mots": int(g["tok_length"].sum()),
            "mots_median_par_auteur": int(mots_auteur.median()),
            "part_top10_auteurs": round(mots_auteur.head(10).sum() / mots_auteur.sum(), 3),
            "versions_ocr_non_corrige": int(g["ocr"].sum()),
        })
    return pd.DataFrame(lignes).set_index("classe")


def auteurs_par_classe(df):
    return (df.groupby(["classe", "author_id"])
              .agg(date=("date", "first"), oeuvres=("book", "nunique"), mots=("tok_length", "sum"))
              .reset_index()
              .sort_values(["classe", "mots"], ascending=[True, False]))


def tags_par_classe(df, prefixe, n=15):
    t = df[["classe", "tags"]].copy()
    t["tag"] = t["tags"].str.split(" :: ")
    t = t.explode("tag")
    t = t[t["tag"].str.startswith(prefixe, na=False)]
    return t.groupby("classe")["tag"].value_counts().groupby(level=0).head(n)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--meta", required=True)
    p.add_argument("--out", default="results/audit")
    args = p.parse_args()

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    df = charger(args.meta)
    resume = resume_par_classe(df)
    auteurs = auteurs_par_classe(df)

    resume.to_csv(out / "corpus_audit.csv")
    auteurs.to_csv(out / "author_statistics.csv", index=False)

    pd.set_option("display.width", 200)
    print(resume, "\n")
    print("Dates des auteurs MSA (H) :")
    print(auteurs[auteurs["classe"] == "MSA"]["date"].describe(), "\n")
    print("Plus gros auteurs MSA :")
    print(auteurs[auteurs["classe"] == "MSA"].head(20).to_string(index=False), "\n")
    print("Categories Shamela les plus frequentes :")
    print(tags_par_classe(df, "ShamAY@", 8))


if __name__ == "__main__":
    main()
