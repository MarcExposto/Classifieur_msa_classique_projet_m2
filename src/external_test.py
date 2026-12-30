"""Experience E4 : test sur un corpus exterieur a OpenITI.

Les modeles M1 et M2 sont entraines sur la partition E1B (meme C que dans E1B.json),
puis appliques a des passages d'un autre corpus, prepares comme ceux d'OpenITI :
meme nettoyage, passages de 100 mots, au plus 30 passages par oeuvre et 100 par auteur.

Corpus pris en charge :
- KSUCCA (arabe classique, textes de shamela.ws jusqu'au IVe siecle H) :
  data/raw/ksucca/textes/ et data/raw/ksucca/metadata.csv (converti depuis metadata.xls)

Contamination : beaucoup de livres de KSUCCA sont aussi dans OpenITI. On retire les
passages qui reprennent mot pour mot des passages d'entrainement (part des 8-grammes
de mots deja vus dans l'entrainement superieure a --seuil).

Un corpus ne contient qu'une classe : la mesure est le rappel (part des passages
classes dans la bonne classe), avec un intervalle a 95 % par bootstrap sur les auteurs.

Usage :
    python src/external_test.py --corpus ksucca
"""

import argparse
import json
import random
from pathlib import Path

import numpy as np
import pandas as pd

from build_passages import RE_ESPACES, RE_PONCT, nettoyer_ligne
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
                           "work_id": m.fichier, "genre": m.genre, "siecle": m.siecle,
                           "label": "CA", "texte": txt})
    return pd.DataFrame(lignes)


def plafonner(df, n, seed):
    """Au plus n passages par auteur, comme pour OpenITI."""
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
    p.add_argument("--corpus", choices=["ksucca"], required=True)
    p.add_argument("--passages", default="data/processed/passages.parquet")
    p.add_argument("--manifests", default="manifests")
    p.add_argument("--modeles", nargs="+", default=["M1", "M2"])
    p.add_argument("--mots", type=int, default=100)
    p.add_argument("--par-oeuvre", type=int, default=30)
    p.add_argument("--par-auteur", type=int, default=100)
    p.add_argument("--marge", type=float, default=0.05)
    p.add_argument("--seuil", type=float, default=0.2,
                   help="part maximale de 8-grammes deja vus a l'entrainement")
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--out", default="results")
    args = p.parse_args()

    rng = random.Random(args.seed)
    ext = passages_ksucca(Path("data/raw/ksucca"), args.mots, args.par_oeuvre, args.marge, rng)
    ext = plafonner(ext, args.par_auteur, args.seed)
    print(f"{args.corpus} : {len(ext)} passages, {ext.author_id.nunique()} auteurs, "
          f"{ext.work_id.nunique()} oeuvres")

    passages = pd.read_parquet(args.passages, columns=["passage_id", "text_clean"])
    parts = charger(passages, Path(args.manifests), "E1B", "text_clean")
    tr = parts["train"]

    vus = set()
    for t in tr["texte"]:
        vus |= ngrammes(t)
    ext["deja_vu"] = part_deja_vue(ext["texte"], vus)
    retires = ext[ext.deja_vu > args.seuil]
    ext = ext[ext.deja_vu <= args.seuil].reset_index(drop=True)
    print(f"  {len(retires)} passages retires (texte deja vu a l'entrainement), "
          f"{len(ext)} gardes ({ext.author_id.nunique()} auteurs)")

    res_e1b = json.load(open(Path(args.out) / "metrics" / "E1B.json", encoding="utf-8"))
    resultats = {"corpus": args.corpus, "classe": "CA", "n_passages": len(ext),
                 "n_auteurs": int(ext.author_id.nunique()), "n_oeuvres": int(ext.work_id.nunique()),
                 "n_retires_deja_vus": len(retires), "seuil_deja_vu": args.seuil, "modeles": {}}
    predictions = ext[["passage_id", "author_id", "work_id", "genre", "siecle", "label"]].copy()

    for modele in args.modeles:
        c = res_e1b[modele]["C"]
        pipe = construire(modele, c).fit(tr["texte"], tr["label_auto"])
        pred = pipe.predict(ext["texte"])
        bon = pred == ext["label"].to_numpy()
        r, ic = rappel_ic(bon, ext["author_id"])
        par_genre = (pd.DataFrame({"genre": ext["genre"], "bon": bon, "auteur": ext["author_id"]})
                     .groupby("genre").agg(passages=("bon", "size"), auteurs=("auteur", "nunique"),
                                           rappel=("bon", "mean"))
                     .sort_values("passages", ascending=False))
        par_siecle = (pd.DataFrame({"siecle": ext["siecle"], "bon": bon})
                      .groupby("siecle").agg(passages=("bon", "size"), rappel=("bon", "mean")))
        resultats["modeles"][modele] = {
            "C": c, "rappel": r, "ic95": ic,
            "rappel_test_E1B": res_e1b[modele]["par_classe"]["CA"]["rappel"],
            "par_genre": par_genre.reset_index().to_dict("records"),
            "par_siecle": par_siecle.reset_index().to_dict("records"),
        }
        predictions[f"pred_{modele}"] = pred
        print(f"  {modele} (C={c}) rappel CA = {r:.3f} [{ic[0]:.3f} ; {ic[1]:.3f}]  "
              f"(test E1B : {res_e1b[modele]['par_classe']['CA']['rappel']:.3f})")

    out_m = Path(args.out) / "metrics"
    out_p = Path(args.out) / "predictions"
    out_p.mkdir(parents=True, exist_ok=True)
    with open(out_m / f"E4_{args.corpus}.json", "w", encoding="utf-8") as f:
        json.dump(resultats, f, ensure_ascii=False, indent=2, default=float)
    predictions.to_csv(out_p / f"E4_{args.corpus}.csv", index=False)


if __name__ == "__main__":
    main()
