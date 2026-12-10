"""Experience E3 : le classifieur depend-il du genre des textes ?

Genres communs aux deux classes :
- CA  : etiquettes de genre d'OpenITI (champ tags, issues de la Shamela), regroupees ;
        une oeuvre dont les etiquettes tombent dans plusieurs genres est classee MIXTE ;
- MSA : annotation manuelle (annotations/genres_msa.csv).
Avec --lettres (par defaut), litterature et langue sont regroupees en LETTRES : la
litterature classique etiquetee est trop rare pour etre etudiee seule, et beaucoup
d'oeuvres classiques portent les deux etiquettes.

Trois analyses, toujours avec une partition par auteur (aucun auteur partage) :
1. resultats du modele deja entraine (E1-B) par genre et par classe ;
2. meme genre des deux cotes : entrainement et test sur un seul genre, CA et MSA
   en nombre egal ; compare a un modele entraine sur tous les genres avec le meme
   nombre de passages (pour separer l'effet du genre de l'effet de la taille) ;
3. changement de genre : entrainement sur un genre, test sur chacun des autres.

Pour 2 et 3, --source complet (par defaut) reconstruit les partitions a partir de
tous les passages, avec les memes etapes et la meme graine que split_dataset.py
(chaque auteur reste dans la meme partition qu'en E1-B), mais equilibre CA et MSA
a l'interieur de chaque genre. --source E1B reprend les passages de E1-B.

Usage :
    python src/experience_genre.py --modele M1
"""

import argparse
import json
from pathlib import Path

import pandas as pd

from evaluate import bootstrap_auteurs, f1_score, mesures
from split_dataset import dedoublonner, partition_auteurs, plafonner
from train_classic import VALEURS_C, charger, construire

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
REGROUPEMENT_LETTRES = {"LITTERATURE": "LETTRES", "LANGUE": "LETTRES"}


def genre_ca(tags, regroupement):
    trouves = {VERS_GENRE[t] for t in str(tags).replace(",", " ").split() if t in VERS_GENRE}
    trouves = {regroupement.get(g, g) for g in trouves}
    if not trouves:
        return None
    return trouves.pop() if len(trouves) == 1 else "MIXTE"


def table_genres(works, annotations, lettres=True):
    regroupement = REGROUPEMENT_LETTRES if lettres else {}
    w = pd.read_csv(works)
    ca = w[w["label"] == "CA"].assign(genre=lambda d: d["tags"].map(lambda t: genre_ca(t, regroupement)))
    msa = pd.read_csv(annotations)[["version_uri", "genre"]]
    msa["genre"] = msa["genre"].replace(regroupement)
    return pd.concat([ca[["version_uri", "genre"]], msa]).set_index("version_uri")["genre"]


def partitions_par_genre(passages, works, genres, seed, par_auteur=100, parts=(0.70, 0.15, 0.15)):
    """Memes etapes que split_dataset.py, puis equilibre CA/MSA dans chaque (genre, partition)."""
    retenues = pd.read_csv(works)
    retenues = set(retenues.loc[retenues["label"].isin(["CA", "MSA"]), "version_uri"])
    df = passages[passages["version_id"].isin(retenues)]
    df = dedoublonner(df)
    df = plafonner(df, par_auteur, seed)
    df["split"] = partition_auteurs(df, parts, seed)
    df["genre"] = df["version_id"].map(genres)
    df = df.rename(columns={"text_clean": "texte"})
    morceaux = []
    for _, g in df.dropna(subset=["genre"]).groupby(["genre", "split"]):
        n = g["label_auto"].value_counts().reindex(["CA", "MSA"]).fillna(0).min()
        if n > 0:
            morceaux += [gc.sample(int(n), random_state=seed) for _, gc in g.groupby("label_auto")]
    out = pd.concat(morceaux)
    return {s: out[out["split"] == s] for s in ("train", "dev", "test")}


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
            "ic95": [round(lo, 4), round(hi, 4)], "n_par_classe": int(len(te) // 2),
            "auteurs": te.groupby("label_auto")["author_id"].nunique().to_dict()}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--passages", default="data/processed/passages.parquet")
    p.add_argument("--manifests", default="manifests")
    p.add_argument("--works", default="manifests/works.csv")
    p.add_argument("--annotations", default="annotations/genres_msa.csv")
    p.add_argument("--modele", default="M1")
    p.add_argument("--source", choices=["complet", "E1B"], default="complet")
    p.add_argument("--sans-lettres", action="store_true", help="garder litterature et langue separees")
    p.add_argument("--min-train", type=int, default=250, help="passages par classe minimum")
    p.add_argument("--min-test", type=int, default=50, help="passages par classe minimum")
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--out", default="results/metrics")
    args = p.parse_args()

    lettres = not args.sans_lettres
    genres = table_genres(args.works, args.annotations, lettres)
    liste_genres = ["RELIGION", "HISTOIRE_BIO", "PENSEE_SCIENCES"] + (
        ["LETTRES"] if lettres else ["LITTERATURE", "LANGUE"])
    res = {"modele": args.modele, "source": args.source, "lettres": lettres}

    passages = pd.read_parquet(args.passages, columns=["passage_id", "version_id", "work_id",
                                                       "author_id", "label_auto", "text_clean"])
    e1b = charger(passages, Path(args.manifests), "E1B", "text_clean")
    if args.source == "complet":
        parts = partitions_par_genre(passages, args.works, genres, args.seed)
        # controle : chaque auteur doit etre dans la meme partition qu'en E1-B
        aff_e1b = pd.concat([m.assign(split=s) for s, m in e1b.items()]).drop_duplicates("author_id")
        aff_e1b = aff_e1b.set_index("author_id")["split"]
        for s, m in parts.items():
            autres = m["author_id"].map(aff_e1b).dropna()
            if (autres != s).any():
                raise SystemExit(f"auteur affecte a une autre partition qu'en E1-B ({s})")
    else:
        parts = e1b
        for m in parts.values():
            m["genre"] = m["passage_id"].str.split("#").str[0].map(genres)

    # 0. repartition des passages et des auteurs par genre
    res["repartition"] = {
        s: m.groupby(["genre", "label_auto"]).agg(passages=("passage_id", "size"),
                                                   auteurs=("author_id", "nunique"))
            .reset_index().to_dict(orient="records")
        for s, m in parts.items()}

    # 1. modele E1-B deja entraine : rappel par genre et par classe (test E1-B)
    pred = pd.read_csv(f"results/predictions/E1B_{args.modele}.csv")
    pred["genre"] = pred["passage_id"].str.split("#").str[0].map(genres).fillna("(sans genre)")
    pred["correct"] = pred["label"] == pred["pred"]
    res["rappel_par_genre_E1B"] = (pred.groupby(["genre", "label"])["correct"]
                                   .agg(passages="size", rappel="mean").round(4).reset_index()
                                   .to_dict(orient="records"))

    # genres assez fournis dans les deux classes
    tr, dev, te = parts["train"], parts["dev"], parts["test"]

    def mini(df, g):
        return df[df["genre"] == g]["label_auto"].value_counts().reindex(["CA", "MSA"]).fillna(0).min()

    utiles = [g for g in liste_genres if mini(tr, g) >= args.min_train and mini(te, g) >= args.min_test]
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
                     "auteurs_train": tr_g.groupby("label_auto")["author_id"].nunique().to_dict(),
                     "test": {h: noter(pipe, tests[h]) for h in utiles}}
        # temoin : meme nombre de passages, tous genres confondus (partitions E1-B)
        tr_tous = equilibre(e1b["train"], n, args.seed)
        dev_tous = equilibre(e1b["dev"], len(dev_g) // 2, args.seed)
        pipe_t, c_t = entrainer(args.modele, tr_tous, dev_tous)
        temoin[g] = {"C": c_t, "n_train_par_classe": n, "test": noter(pipe_t, tests[g])}
        print(g, "train", n, "| meme genre :", croise[g]["test"][g]["f1_macro"],
              croise[g]["test"][g]["ic95"], "| tous genres, meme taille :", temoin[g]["test"]["f1_macro"])
    res["entraine_sur_un_genre"] = croise
    res["temoin_tous_genres_meme_taille"] = temoin

    # modele complet : tout l'entrainement E1-B (tous genres), C retenu en E1-B, teste par genre
    c_e1b = json.load(open(Path(args.out) / "E1B.json", encoding="utf-8"))[args.modele]["C"]
    pipe_c = construire(args.modele, c_e1b).fit(e1b["train"]["texte"], e1b["train"]["label_auto"])
    res["modele_complet_E1B"] = {"C": c_e1b, "test": {g: noter(pipe_c, tests[g]) for g in utiles}}
    for g in utiles:
        print(g, "| modele complet E1-B :", res["modele_complet_E1B"]["test"][g]["f1_macro"],
              res["modele_complet_E1B"]["test"][g]["ic95"])

    suffixe = ("" if args.source == "complet" else "_E1B") + ("" if lettres else "_sans_lettres")
    Path(args.out).mkdir(parents=True, exist_ok=True)
    with open(Path(args.out) / f"E3_genre_{args.modele}{suffixe}.json", "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=2, default=float)

    print("\nF1 macro, lignes = genre d'entrainement, colonnes = genre de test")
    print(pd.DataFrame({g: {h: croise[g]["test"][h]["f1_macro"] for h in utiles} for g in utiles}).T)
    print("\nPassages de test par classe et auteurs :")
    for g in utiles:
        print(g, tests[g].groupby("label_auto").agg(passages=("passage_id", "size"),
                                                    auteurs=("author_id", "nunique")).to_dict())


if __name__ == "__main__":
    main()
