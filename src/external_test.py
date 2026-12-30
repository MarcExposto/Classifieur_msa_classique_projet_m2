"""Experience E4 : test sur un corpus exterieur a OpenITI.

Les modeles M1 et M2 sont entraines sur la partition E1B (meme C que dans E1B.json),
puis appliques a des passages d'un autre corpus, prepares comme ceux d'OpenITI :
meme nettoyage, passages de 100 mots, au plus 30 passages par oeuvre et 100 par auteur.

Corpus pris en charge :
- ksucca : KSUCCA (arabe classique, textes de shamela.ws jusqu'au IVe siecle H),
  data/raw/ksucca/textes/ et data/raw/ksucca/metadata.csv (converti depuis metadata.xls) ;
- presse : echantillon du corpus de presse Abu El-Khair (MSA, 10 journaux de 8 pays),
  data/raw/abuelkhair/echantillon.parquet (src/telecharger_presse.py). On saute les
  premiers mots de chaque article (lieu, nom du journal), on garde un passage par
  article et au plus --par-journal passages par journal.

Contamination : beaucoup de livres de KSUCCA sont aussi dans OpenITI. On retire les
passages qui reprennent mot pour mot des passages d'entrainement (part des 8-grammes
de mots deja vus dans l'entrainement superieure a --seuil).

Chaque corpus ne contient qu'une classe : pour chacun, la mesure est le rappel (part des
passages classes dans la bonne classe), avec un intervalle a 95 % par bootstrap sur les
auteurs (KSUCCA) ou les journaux (presse). Avec les deux corpus, on calcule aussi le
F1 macro sur l'ensemble, avec autant de passages dans chaque classe.

Usage :
    python src/external_test.py --corpus ksucca presse
"""

import argparse
import json
import random
from pathlib import Path

import numpy as np
import pandas as pd

from build_passages import RE_ESPACES, RE_PONCT, nettoyer_ligne
from evaluate import bootstrap_auteurs, mesures
from train_classic import charger, construire


def passages_ksucca(dossier, n_mots, par_oeuvre, marge, rng):
    meta = pd.read_csv(dossier / "metadata.csv").rename(columns={
        "File Name": "fichier", "Author": "auteur", "Subgenre": "genre", "Hijri Century": "siecle"})
    fichiers = {f.stem.upper(): f for f in (dossier / "textes").rglob("*.txt")}
    lignes = []
    for m in meta.itertuples():
        f = fichiers.get(str(m.fichier).upper())
        if f is None:
            continue
        texte = f.read_text(encoding="utf-8-sig", errors="ignore")
        mots = []
        for ligne in texte.splitlines():
            mots += nettoyer_ligne(ligne).split()
        passages = [(i, " ".join(mots[i:i + n_mots])) for i in range(0, len(mots) - n_mots + 1, n_mots)]
        k = int(len(passages) * marge)
        utiles = passages[k:len(passages) - k] if k else passages
        auteur = m.auteur if isinstance(m.auteur, str) else "(sans auteur)"
        for pos, txt in rng.sample(utiles, min(par_oeuvre, len(utiles))):
            lignes.append({"passage_id": f"KSUCCA.{m.fichier}#{pos}", "author_id": auteur,
                           "work_id": m.fichier, "detail": m.genre, "siecle": m.siecle,
                           "label": "CA", "texte": txt})
    return pd.DataFrame(lignes)


def passages_presse(chemin, n_mots, saut, rng):
    articles = pd.read_parquet(chemin)
    lignes = []
    for a in articles.itertuples():
        mots = []
        for ligne in str(a.texte).splitlines():
            mots += nettoyer_ligne(ligne).split()
        mots = mots[saut:]
        passages = [(i, " ".join(mots[i:i + n_mots])) for i in range(0, len(mots) - n_mots + 1, n_mots)]
        if not passages:
            continue
        pos, txt = rng.choice(passages)
        lignes.append({"passage_id": f"AbuElKhair.{a.position}#{pos}", "author_id": a.journal,
                       "work_id": str(a.position), "detail": f"{a.journal} ({a.pays})",
                       "label": "MSA", "texte": txt})
    return pd.DataFrame(lignes)


def plafonner(df, n, seed):
    """Au plus n passages par auteur (ou par journal)."""
    return df.sample(frac=1, random_state=seed).groupby("author_id").head(n).reset_index(drop=True)


def ngrammes(texte, n=8):
    mots = texte.split()
    return {" ".join(mots[i:i + n]) for i in range(len(mots) - n + 1)}


def part_deja_vue(textes, vus):
    parts = []
    for t in textes:
        g = ngrammes(t)
        parts.append(len(g & vus) / len(g) if g else 0.0)
    return np.array(parts)


def rappel_ic(bon, auteurs, n_tirages=1000, seed=42):
    """Rappel et intervalle a 95 %, en tirant les auteurs avec remise."""
    bon, auteurs = np.asarray(bon), np.asarray(auteurs)
    rng = np.random.default_rng(seed)
    uniques = np.unique(auteurs)
    index = {a: np.flatnonzero(auteurs == a) for a in uniques}
    scores = []
    for _ in range(n_tirages):
        idx = np.concatenate([index[a] for a in rng.choice(uniques, size=len(uniques), replace=True)])
        scores.append(bon[idx].mean())
    return float(bon.mean()), [float(np.percentile(scores, 2.5)), float(np.percentile(scores, 97.5))]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--corpus", nargs="+", choices=["ksucca", "presse"], default=["ksucca", "presse"])
    p.add_argument("--passages", default="data/processed/passages.parquet")
    p.add_argument("--manifests", default="manifests")
    p.add_argument("--modeles", nargs="+", default=["M1", "M2"])
    p.add_argument("--mots", type=int, default=100)
    p.add_argument("--par-oeuvre", type=int, default=30)
    p.add_argument("--par-auteur", type=int, default=100)
    p.add_argument("--par-journal", type=int, default=500)
    p.add_argument("--fichier-presse", default="data/raw/abuelkhair/echantillon.parquet")
    p.add_argument("--saut", type=int, default=10, help="mots sautes au debut de chaque article")
    p.add_argument("--marge", type=float, default=0.05)
    p.add_argument("--seuil", type=float, default=0.2,
                   help="part maximale de 8-grammes deja vus a l'entrainement")
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--out", default="results")
    args = p.parse_args()

    rng = random.Random(args.seed)
    corpus = {}
    if "ksucca" in args.corpus:
        df = passages_ksucca(Path("data/raw/ksucca"), args.mots, args.par_oeuvre, args.marge, rng)
        corpus["ksucca"] = plafonner(df, args.par_auteur, args.seed)
    if "presse" in args.corpus:
        df = passages_presse(Path(args.fichier_presse), args.mots, args.saut, rng)
        corpus["presse"] = plafonner(df, args.par_journal, args.seed)

    passages = pd.read_parquet(args.passages, columns=["passage_id", "text_clean"])
    parts = charger(passages, Path(args.manifests), "E1B", "text_clean")
    tr = parts["train"]
    vus = set()
    for t in tr["texte"]:
        vus |= ngrammes(t)

    resultats = {"seuil_deja_vu": args.seuil, "corpus": {}, "modeles": {}}
    for nom, df in corpus.items():
        df["deja_vu"] = part_deja_vue(df["texte"], vus)
        n_retires = int((df.deja_vu > args.seuil).sum())
        df = df[df.deja_vu <= args.seuil].reset_index(drop=True)
        corpus[nom] = df
        resultats["corpus"][nom] = {"classe": df["label"].iloc[0], "n_passages": len(df),
                                    "n_groupes": int(df.author_id.nunique()),
                                    "n_retires_deja_vus": n_retires}
        print(f"{nom} : {len(df)} passages ({df.label.iloc[0]}), {df.author_id.nunique()} auteurs ou journaux, "
              f"{n_retires} retires (texte deja vu a l'entrainement)")

    ext = pd.concat(corpus.values(), ignore_index=True)
    # ensemble equilibre pour le F1 macro : autant de passages dans chaque classe
    equilibre = None
    if ext["label"].nunique() == 2:
        n = ext["label"].value_counts().min()
        equilibre = ext.groupby("label", group_keys=False).sample(n=n, random_state=args.seed).index

    res_e1b = json.load(open(Path(args.out) / "metrics" / "E1B.json", encoding="utf-8"))
    predictions = ext[["passage_id", "author_id", "work_id", "detail", "siecle", "label"]].copy()
    for modele in args.modeles:
        c = res_e1b[modele]["C"]
        pipe = construire(modele, c).fit(tr["texte"], tr["label_auto"])
        pred = pipe.predict(ext["texte"])
        predictions[f"pred_{modele}"] = pred
        bon = pred == ext["label"].to_numpy()
        r_m = {"C": c, "par_corpus": {}}
        for nom in corpus:
            idx = ext.index[ext.passage_id.isin(corpus[nom].passage_id)]
            classe = corpus[nom]["label"].iloc[0]
            r, ic = rappel_ic(bon[idx], ext.loc[idx, "author_id"])
            detail = (pd.DataFrame({"detail": ext.loc[idx, "detail"], "bon": bon[idx],
                                    "groupe": ext.loc[idx, "author_id"]})
                      .groupby("detail").agg(passages=("bon", "size"), groupes=("groupe", "nunique"),
                                             rappel=("bon", "mean"))
                      .sort_values("passages", ascending=False))
            r_m["par_corpus"][nom] = {"rappel": r, "ic95": ic,
                                      "rappel_test_E1B": res_e1b[modele]["par_classe"][classe]["rappel"],
                                      "detail": detail.reset_index().to_dict("records")}
            print(f"  {modele} (C={c}) {nom} : rappel {classe} = {r:.3f} [{ic[0]:.3f} ; {ic[1]:.3f}]  "
                  f"(test E1B : {res_e1b[modele]['par_classe'][classe]['rappel']:.3f})")
        if equilibre is not None:
            e = ext.loc[equilibre]
            m = mesures(e["label"], pred[equilibre])
            m["ic95_f1_macro"] = bootstrap_auteurs(e["label"], pred[equilibre], e["author_id"])
            m["n_par_classe"] = int(len(e) // 2)
            r_m["ensemble"] = m
            print(f"  {modele} ensemble equilibre ({len(e) // 2} par classe) : F1 macro = {m['f1_macro']:.3f} "
                  f"[{m['ic95_f1_macro'][0]:.3f} ; {m['ic95_f1_macro'][1]:.3f}]  (test E1B : {res_e1b[modele]['f1_macro']:.3f})")
        resultats["modeles"][modele] = r_m

    out_m = Path(args.out) / "metrics"
    out_p = Path(args.out) / "predictions"
    out_p.mkdir(parents=True, exist_ok=True)
    nom = "E4_" + "_".join(args.corpus)
    with open(out_m / f"{nom}.json", "w", encoding="utf-8") as f:
        json.dump(resultats, f, ensure_ascii=False, indent=2, default=float)
    predictions.to_csv(out_p / f"{nom}.csv", index=False)


if __name__ == "__main__":
    main()
