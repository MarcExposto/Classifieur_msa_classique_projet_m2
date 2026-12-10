"""Selection des oeuvres OpenITI et etiquetage CA / MSA.

Regles :
- textes en arabe, OCR corrige ;
- CA si l'auteur est mort avant 1200 H, MSA s'il est mort apres 1350 H ;
- exclusions : manuscrits, auteurs collectifs, anonymes ou institutionnels,
  et textes modernes dont les metadonnees designent en fait un auteur classique
  (edition ou commentaire d'un texte ancien range sous le nom de l'editeur).

Usage :
    python src/select_works.py --meta data/raw/OpenITI_metadata_2025-1-9_pri.tsv \
        --out manifests/works.csv
"""

import argparse
import re
from pathlib import Path

import pandas as pd

SEUIL_CA = 1200
SEUIL_MSA = 1350

# Identifiants qui ne designent pas un auteur unique (date conventionnelle 1450 H)
NON_AUTEURS = {
    "1450Anonymous", "1450AnonymousTranslator", "1450Multiple", "1450MultipleAuthors",
    "1450CulamaNajd", "1450DarIftaMisriyya", "1450DarTaqrib", "1450JamicaIslamiyya",
    "1450LajnaDaima", "1450LajnatQuranWaSunna", "1450MajalisAlMuhammad",
    "1450MajmacFikrIslami", "1450MawqicIslam", "1450MawsucaShicriya",
    "1450MuassasatImamZayd", "1450MutamarImamRida", "1450TullabKSU",
    "1450WizaraAwqafMisriyya",
}

# Auteurs classiques parfois cites sans date dans le champ author_ar
NOMS_CLASSIQUES = ["ابن تيمية", "أحمد بن حنبل", "البخاري", "ابن حجر", "ابن السكيت", "ابن كثير"]

RE_DECES = re.compile(r"(?:المتوفى|المتوف|توفي)\s*[:：]?\s*(?:نحو|بعد|سنة)?\s*(\d{2,4})")


def deces_mentionnes(texte):
    return [int(x) for x in RE_DECES.findall(texte or "")]


def motif_exclusion(ligne):
    if ligne["author_id"].startswith("MS"):
        return "manuscrit"
    if ligne["ocr"]:
        return "ocr_non_corrige"
    if pd.isna(ligne["date"]):
        return "date_inconnue"
    if SEUIL_CA <= ligne["date"] <= SEUIL_MSA:
        return "transition"
    if ligne["author_id"] in NON_AUTEURS:
        return "auteur_collectif_ou_institution"
    if ligne["date"] > SEUIL_MSA:
        auteur_ar = ligne["author_ar"]
        if "مجهول" in auteur_ar:
            return "auteur_classique_dans_metadonnees"
        if any(d < SEUIL_CA for d in deces_mentionnes(auteur_ar)):
            return "auteur_classique_dans_metadonnees"
        if any(nom in auteur_ar for nom in NOMS_CLASSIQUES):
            return "auteur_classique_dans_metadonnees"
    return ""


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--meta", required=True)
    p.add_argument("--out", default="manifests/works.csv")
    p.add_argument("--exclusions", default="manifests/exclusions_manuelles.csv",
                   help="liste d'oeuvres exclues apres lecture (colonne version_uri)")
    args = p.parse_args()

    df = pd.read_csv(args.meta, sep="\t", dtype=str, keep_default_na=False)
    df = df[df["language"] == "ara"].copy()
    df["date"] = pd.to_numeric(df["date"].replace("", None), errors="coerce")
    df["tok_length"] = pd.to_numeric(df["tok_length"], errors="coerce").fillna(0).astype(int)
    df["author_id"] = df["version_uri"].str.split(".").str[0]
    df["ocr"] = df["uncorrected_OCR"].str.lower() == "true"

    df["exclusion_reason"] = df.apply(motif_exclusion, axis=1)

    # Exclusions decidees a la lecture (D14) : textes ranges en MSA mais composes
    # surtout de texte ancien (extraits, abreges, editions)
    if args.exclusions and Path(args.exclusions).exists():
        manuelles = pd.read_csv(args.exclusions)
        a_exclure = df["version_uri"].isin(manuelles["version_uri"]) & (df["exclusion_reason"] == "")
        df.loc[a_exclure, "exclusion_reason"] = "texte_ancien_sous_editeur_moderne"

    df["label"] = df["date"].apply(lambda d: "CA" if d < SEUIL_CA else "MSA")
    df.loc[df["exclusion_reason"] != "", "label"] = ""

    colonnes = ["version_uri", "book", "author_id", "date", "author_ar", "title_ar",
                "tok_length", "local_path", "tags", "label", "exclusion_reason"]
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    df[colonnes].to_csv(args.out, index=False)

    garde = df[df["label"] != ""]
    print("Exclusions :")
    print(df["exclusion_reason"].replace("", "(garde)").value_counts(), "\n")
    print(garde.groupby("label").agg(auteurs=("author_id", "nunique"),
                                     oeuvres=("book", "nunique"),
                                     mots=("tok_length", "sum")))


if __name__ == "__main__":
    main()
