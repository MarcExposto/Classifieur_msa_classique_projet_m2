"""Experience E3 : le classifieur depend-il du genre des textes ?

Genres (5 grands genres communs aux deux classes) :
- CA  : etiquettes de genre d'OpenITI (champ tags, issues de la Shamela), regroupees ;
        une oeuvre dont les etiquettes tombent dans plusieurs genres est classee MIXTE ;
- MSA : annotation manuelle (annotations/genres_msa.csv).

Trois analyses, toutes sur la partition par auteur E1-B (aucun auteur partage) :
1. resultats du modele deja entraine (E1-B) par genre et par classe ;
2. meme genre des deux cotes : entrainement et test sur un seul genre, CA et MSA
   en nombre egal ; compare a un modele entraine sur tous les genres avec le meme
   nombre de passages (pour separer l'effet du genre de l'effet de la taille) ;
3. changement de genre : entrainement sur un genre, test sur chacun des autres.

Usage :
    python src/experience_genre.py --modele M1
"""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from evaluate import bootstrap_auteurs, f1_score, mesures
from train_classic import VALEURS_C, charger, construire

GENRES = ["RELIGION", "HISTOIRE_BIO", "LITTERATURE", "PENSEE_SCIENCES", "LANGUE"]

ETIQUETTES_CA = {
    # les etiquettes d'ecole ou de courant (SUNNI, SHICI, HANAFI...) et d'auteur
    # (IBNTAYMIYYA...) ne designent pas un genre : elles sont ignorees
    "RELIGION": "HADITH AJZA FIQH CAQAID CULUM QURAN TAFSIR ADHKAR AKHLAQ RAQAIQ "
                "USUL MASAIL SULUK QAWACID TAKHRIJ CILAL MUSTALAHAT MILAL ADILLA "
                "FATAWA TAZKIYA TASAWWUF AHKAM QIRAAT TAJWID SUNAN SAHIH DACIF MAWDUC MASANID "
                "NASIKH MANSUKH MUSHKIL NABI SHAMAIL QADA RUDUD FIRAQ USULIYYA AMALI "
                "MAJALIS THIQAT DACWA FADAIL SUALAT",
    "HISTOIRE_BIO": "TARAJIM TABAQAT TARIKH ANSAB WAFAYAT BULDAN JUGHRAFIYA SIRA RIHLAT "
                    "CHRONOMULTIPLE ASHAB FUTUH MUDHAKKARAT MUFASSIRUN",
    "LITTERATURE": "ADAB SHICR QISAS TARAIF AMTHAL CAJAIB",
    "LANGUE": "BALAGHA NAHW SARF MACAJIM LUGHA GHARIB FASAHA CARUD ICRAB KITABA",
    "PENSEE_SCIENCES": "TIBB FALSAFA MANTIQ CIRFAN SIYASA ADMINISTRATION COSMOLOGY",
}
VERS_GENRE = {"_" + e: g for g, liste in ETIQUETTES_CA.items() for e in liste.split()}


def genre_ca(tags):
    trouves = {VERS_GENRE[t] for t in str(tags).replace(",", " ").split() if t in VERS_GENRE}
    if not trouves:
        return None
    return trouves.pop() if len(trouves) == 1 else "MIXTE"


def table_genres(works, annotations):
    w = pd.read_csv(works)
    ca = w[w["label"] == "CA"].assign(genre=lambda d: d["tags"].map(genre_ca))
    msa = pd.read_csv(annotations)[["version_uri", "genre"]]
    return pd.concat([ca[["version_uri", "genre"]], msa]).set_index("version_uri")["genre"]


def equilibre(df, n, seed):
    """n passages par classe (ou moins si une classe n'en a pas assez)."""
    n = min(n, df["label_auto"].value_counts().min())
    return pd.concat([g.sample(n, random_state=seed) for _, g in df.groupby("label_auto")])


def entrainer(modele, tr, dev):
    scores = {}
    for c in VALEURS_C:
        pipe = construire(modele, c).fit(tr["texte"], tr["label_auto"])
        scores[c] = f1_score(dev["label_auto"], pipe.predict(dev["texte"]), average="macro")
    c = max(scores, key=scores.get)
    return construire(modele, c).fit(tr["texte"], tr["label_auto"]), c


def noter(pipe, te):
    pred = pipe.predict(te["texte"])
    lo, hi = bootstrap_auteurs(te["label_auto"], pred, te["author_id"])
    return {"f1_macro": round(mesures(te["label_auto"], pred)["f1_macro"], 4),
            "ic95": [round(lo, 4), round(hi, 4)], "n_par_classe": int(len(te) // 2)}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--passages", default="data/processed/passages.parquet")
    p.add_argument("--manifests", default="manifests")
    p.add_argument("--works", default="manifests/works.csv")
    p.add_argument("--annotations", default="annotations/genres_msa.csv")
    p.add_argument("--modele", default="M1")
    p.add_argument("--min-train", type=int, default=250, help="passages par classe minimum")
    p.add_argument("--min-test", type=int, default=50, help="passages par classe minimum")
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--out", default="results/metrics")
    args = p.parse_args()

    genres = table_genres(args.works, args.annotations)
    passages = pd.read_parquet(args.passages, columns=["passage_id", "text_clean"])
    parts = charger(passages, Path(args.manifests), "E1B", "text_clean")
    for s, m in parts.items():
        m["genre"] = m["passage_id"].str.split("#").str[0].map(genres)
    res = {"modele": args.modele}

    # 0. repartition des passages par genre
    rep = {s: m.groupby(["genre", "label_auto"]).size().unstack(fill_value=0).to_dict(orient="index")
           for s, m in parts.items()}
    rep["sans_genre"] = {s: m.groupby("label_auto")["genre"].apply(lambda g: int(g.isna().sum())).to_dict()
                         for s, m in parts.items()}
    res["repartition"] = rep

    # 1. modele E1-B deja entraine : rappel par genre et par classe
    pred = pd.read_csv(f"results/predictions/E1B_{args.modele}.csv")
    pred["genre"] = pred["passage_id"].str.split("#").str[0].map(genres).fillna("(sans genre)")
    pred["correct"] = pred["label"] == pred["pred"]
    res["rappel_par_genre"] = (pred.groupby(["genre", "label"])["correct"]
                               .agg(passages="size", rappel="mean").round(4).reset_index()
                               .to_dict(orient="records"))

    # genres assez fournis dans les deux classes
    tr, dev, te = parts["train"], parts["dev"], parts["test"]
    utiles = [g for g in GENRES
              if tr[tr["genre"] == g]["label_auto"].value_counts().reindex(["CA", "MSA"]).min() >= args.min_train
              and te[te["genre"] == g]["label_auto"].value_counts().reindex(["CA", "MSA"]).min() >= args.min_test]
    res["genres_retenus"] = utiles
    print("Genres retenus :", utiles)

    # 2 et 3. un modele par genre, teste sur chaque genre ; temoin tous genres a taille egale
    tests = {g: equilibre(te[te["genre"] == g], 10**9, args.seed) for g in utiles}
    croise, temoin = {}, {}
    for g in utiles:
        tr_g = equilibre(tr[tr["genre"] == g], 10**9, args.seed)
        dev_g = equilibre(dev[dev["genre"] == g], 10**9, args.seed)
        n = len(tr_g) // 2
        pipe, c = entrainer(args.modele, tr_g, dev_g)
        croise[g] = {"C": c, "n_train_par_classe": n,
                     "test": {h: noter(pipe, tests[h]) for h in utiles}}
        # temoin : meme nombre de passages, tous genres confondus (validation complete)
        tr_tous = equilibre(tr, n, args.seed)
        pipe_t, c_t = entrainer(args.modele, tr_tous, equilibre(dev, len(dev_g) // 2, args.seed))
        temoin[g] = {"C": c_t, "n_train_par_classe": n, "test": noter(pipe_t, tests[g])}
        print(g, "train", n, "| meme genre :", croise[g]["test"][g]["f1_macro"],
              "| tous genres, meme taille :", temoin[g]["test"]["f1_macro"])
    res["entraine_sur_un_genre"] = croise
    res["temoin_tous_genres_meme_taille"] = temoin

    # modele complet E1-B sur chaque test de genre (memes passages)
    complet = {}
    for g in utiles:
        q = pred[pred["passage_id"].isin(tests[g]["passage_id"])]
        lo, hi = bootstrap_auteurs(q["label"], q["pred"], q["author_id"])
        complet[g] = {"f1_macro": round(mesures(q["label"], q["pred"])["f1_macro"], 4),
                      "ic95": [round(lo, 4), round(hi, 4)]}
    res["modele_complet_E1B"] = complet

    Path(args.out).mkdir(parents=True, exist_ok=True)
    with open(Path(args.out) / f"E3_genre_{args.modele}.json", "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=2, default=float)

    print("\nF1 macro, lignes = genre d'entrainement, colonnes = genre de test")
    print(pd.DataFrame({g: {h: croise[g]["test"][h]["f1_macro"] for h in utiles} for g in utiles}).T)


if __name__ == "__main__":
    main()
