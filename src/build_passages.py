"""Nettoyage des textes OpenITI et decoupage en passages.

Lit les oeuvres retenues (manifests/works.csv) directement dans l'archive zip,
retire le balisage OpenITI et les ajouts editoriaux, puis decoupe chaque section
en passages de N mots. Un echantillon de passages est garde par oeuvre.

Usage :
    python src/build_passages.py --zip data/raw/OpenITI-pri-data_v9.zip \
        --works manifests/works.csv --out data/processed/passages.parquet
"""

import argparse
import random
import re
import unicodedata
import zipfile
from pathlib import Path

import pandas as pd

# --- balisage OpenITI -------------------------------------------------------
RE_PAGE = re.compile(r"PageV\w+")
RE_MILESTONE = re.compile(r"\bms\d+\b")
RE_TAG = re.compile(r"@[A-Za-z0-9_]+@?")          # @QB@, @QE@, @HAD@, @HAD05...
RE_POESIE = re.compile(r"%~%")
RE_SYMBOLES = re.compile(r"[$|]|\* \* \*|#~:\w+:")

# --- ajouts editoriaux ------------------------------------------------------
CHIFFRES = "0-9٠-٩۰-۹"
RE_REF_CROCHET = re.compile(rf"\[[^\]]{{0,40}}[{CHIFFRES}][^\]]{{0,40}}\]")   # [الحج: 52], [151]
RE_REF_PAREN = re.compile(rf"\([^()]{{0,40}}[{CHIFFRES}][^()]{{0,40}}\)")      # (1), (ج 3 ص 45), (مسألة 12)
RE_REF_TOME_PAGE = re.compile(rf"(?:\bج\s*[{CHIFFRES}]+\s*[،,/]?\s*)?\bص\s*[{CHIFFRES}]+")   # ج 3 ص 45, ص 12
RE_DATE = re.compile(rf"[{CHIFFRES}]+\s*(?:هـ|ه\b|م\b)\.?")                  # 310 هـ, 1990 م
RE_REF_TOME = re.compile(rf"\bج\s*[{CHIFFRES}]+")                            # ج 3 (tome sans page)
RE_INTERVALLE = re.compile(rf"[{CHIFFRES}]+\s*(?:و|-|–)\s*[{CHIFFRES}]+")     # 3 و 4, 12-15
RE_CHIFFRES = re.compile(rf"[{CHIFFRES}]+")
RE_LATIN = re.compile(r"[A-Za-z]+")
RE_CROCHETS = re.compile(r"[\[\]{}«»\"]")
RE_METRE = re.compile(r"البحر\s*:\s*[^\s%]+(?:\s+(?:تام|مجزوء|مشطور|منهوك))?")   # metre ajoute par l'editeur

# --- normalisation (P1) -----------------------------------------------------
RE_HARAKAT = re.compile(r"[ً-ْٰۖ-ۭ]")
TATWEEL = "ـ"
RE_PONCT_SEULE = re.compile(r"(?<!\S)[^\w\s]+(?!\S)")    # ponctuation isolee
RE_ESPACES = re.compile(r"\s+")

# --- ponctuation (pour la variante sans ponctuation) ------------------------
RE_PONCT = re.compile(r"[^\w\s]")


def nettoyer_ligne(ligne):
    ligne = RE_PAGE.sub(" ", ligne)
    ligne = RE_MILESTONE.sub(" ", ligne)
    ligne = RE_TAG.sub(" ", ligne)
    ligne = RE_POESIE.sub(" ", ligne)
    ligne = RE_SYMBOLES.sub(" ", ligne)
    ligne = RE_METRE.sub(" ", ligne)
    ligne = RE_REF_CROCHET.sub(" ", ligne)
    ligne = RE_REF_PAREN.sub(" ", ligne)
    ligne = RE_REF_TOME_PAGE.sub(" ", ligne)
    ligne = RE_DATE.sub(" ", ligne)
    ligne = RE_REF_TOME.sub(" ", ligne)
    ligne = RE_INTERVALLE.sub(" ", ligne)
    ligne = RE_CHIFFRES.sub(" ", ligne)
    ligne = RE_LATIN.sub(" ", ligne)
    ligne = RE_CROCHETS.sub(" ", ligne)
    ligne = unicodedata.normalize("NFKC", ligne)
    ligne = RE_HARAKAT.sub("", ligne).replace(TATWEEL, "")
    ligne = RE_PONCT_SEULE.sub(" ", ligne)
    return RE_ESPACES.sub(" ", ligne).strip()


def sections(texte):
    """Decoupe le texte (apres l'entete) en sections, delimitees par les titres ###."""
    debut = texte.find("#META#Header#End#")
    if debut >= 0:
        texte = texte[debut + len("#META#Header#End#"):]
    courant = []
    for ligne in texte.splitlines():
        if ligne.startswith("###"):
            if courant:
                yield " ".join(courant)
            courant = []
            continue
        if ligne.startswith("#~:"):
            continue
        if ligne.startswith("~~"):
            ligne = ligne[2:]
        elif ligne.startswith("#"):
            ligne = ligne.lstrip("#")
        propre = nettoyer_ligne(ligne)
        if propre:
            courant.append(propre)
    if courant:
        yield " ".join(courant)


def decouper(texte, n_mots):
    """Passages de n_mots consecutifs a l'interieur de chaque section ; le reste est ignore.

    La position renvoyee est celle du premier mot dans l'oeuvre entiere (texte nettoye),
    ce qui rend l'identifiant du passage unique.
    """
    passages = []
    decalage = 0
    for sec in sections(texte):
        mots = sec.split()
        for i in range(0, len(mots) - n_mots + 1, n_mots):
            passages.append((decalage + i, " ".join(mots[i:i + n_mots])))
        decalage += len(mots)
    return passages


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--zip", required=True)
    p.add_argument("--works", default="manifests/works.csv")
    p.add_argument("--out", default="data/processed/passages.parquet")
    p.add_argument("--mots", type=int, default=100)
    p.add_argument("--par-oeuvre", type=int, default=30, help="passages gardes par oeuvre")
    p.add_argument("--marge", type=float, default=0.05,
                   help="part du debut et de la fin de chaque oeuvre ignoree (introductions, index)")
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--limite", type=int, default=0, help="nombre d'oeuvres a traiter (test)")
    args = p.parse_args()

    rng = random.Random(args.seed)
    works = pd.read_csv(args.works)
    works = works[works["label"].isin(["CA", "MSA"])]
    if args.limite:
        works = works.groupby("label").head(args.limite // 2)

    archive = zipfile.ZipFile(args.zip)
    fichiers = {}
    for nom in archive.namelist():
        cle = re.sub(r"\.(mARkdown|completed|inProgress)$", "", nom)
        fichiers[cle] = nom

    lignes = []
    for k, w in enumerate(works.itertuples(), 1):
        texte = archive.read(fichiers[w.version_uri]).decode("utf-8", "ignore")
        passages = decouper(texte, args.mots)
        marge = int(len(passages) * args.marge)
        utiles = passages[marge:len(passages) - marge] if marge else passages
        choisis = rng.sample(utiles, min(args.par_oeuvre, len(utiles)))
        for pos, txt in choisis:
            lignes.append({
                "passage_id": f"{w.version_uri}#{pos}",
                "author_id": w.author_id,
                "author_death_h": int(w.date),
                "work_id": w.book,
                "version_id": w.version_uri,
                "source": "OpenITI-2025.1.9",
                "label_auto": w.label,
                "passage_start": pos,
                "passage_end": pos + args.mots,
                "text_clean": txt,
                "text_nopunct": RE_ESPACES.sub(" ", RE_PONCT.sub(" ", txt)).strip(),
                "word_count": len(txt.split()),
                "char_count": len(txt),
                "preprocessing_version": "P1",
            })
        if k % 500 == 0:
            print(f"{k}/{len(works)} oeuvres, {len(lignes)} passages")

    df = pd.DataFrame(lignes)
    if df["passage_id"].duplicated().any():
        raise SystemExit("identifiants de passage en double")
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(args.out, index=False)
    print(df.groupby("label_auto").agg(passages=("passage_id", "size"),
                                       auteurs=("author_id", "nunique"),
                                       oeuvres=("work_id", "nunique")))


if __name__ == "__main__":
    main()
