"""Entrainement et evaluation des modeles simples M0, M1, M2.

M0 : baseline naive (classe la plus frequente, et tirage au hasard stratifie)
M1 : n-grammes de caracteres (2 a 5) + TF-IDF + SVM lineaire
M2 : n-grammes de mots (1 et 2) + TF-IDF + regression logistique
M5 : comme M2, mais sur les sous-mots WordPiece du vocabulaire de CAMeLBERT
     (les clitiques colles au mot, comme « و » ou « بال », deviennent des unites a part)

Le parametre C est choisi sur la validation ; le test ne sert qu'a la note finale.

Variante text_norm (D11) : orthographe normalisee, calculee a partir de text_clean
(alif maqsura « ى » -> « ي », alifs avec hamza « أ إ آ » -> « ا »), pour verifier que
les graphies propres a certains editeurs ne servent pas d'indice.

Usage :
    python src/train_classic.py --experience E1B
    python src/train_classic.py --experience E1A --texte text_nopunct
    python src/train_classic.py --experience E1B --texte text_norm
"""

import argparse
import json
import re
import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.svm import LinearSVC

from evaluate import bootstrap_auteurs, f1_score, mesures

VALEURS_C = [0.1, 1, 10]
TOKENIZER_M5 = "CAMeL-Lab/bert-base-arabic-camelbert-msa"   # meme vocabulaire que M3 et M4
RE_ALIFS = re.compile("[أإآ]")


def normaliser(texte):
    """Orthographe normalisee (D11) : « ى » -> « ي », « أ إ آ » -> « ا »."""
    return RE_ALIFS.sub("ا", texte).replace("ى", "ي")


def construire(modele, c):
    if modele == "M1":
        return Pipeline([
            ("tfidf", TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), min_df=2,
                                      max_features=100_000, sublinear_tf=True)),
            ("clf", LinearSVC(C=c)),
        ])
    if modele == "M2":
        return Pipeline([
            ("tfidf", TfidfVectorizer(analyzer="word", ngram_range=(1, 2), min_df=2,
                                      max_features=100_000, sublinear_tf=True,
                                      token_pattern=r"\S+")),
            ("clf", LogisticRegression(C=c, max_iter=2000)),
        ])
    if modele == "M5":
        from transformers import AutoTokenizer
        decoupe = AutoTokenizer.from_pretrained(TOKENIZER_M5).tokenize
        return Pipeline([
            ("tfidf", TfidfVectorizer(tokenizer=decoupe, token_pattern=None, lowercase=False,
                                      ngram_range=(1, 2), min_df=2, max_features=100_000,
                                      sublinear_tf=True)),
            ("clf", LogisticRegression(C=c, max_iter=2000)),
        ])
    raise ValueError(modele)


def charger(passages, manifests, experience, colonne):
    textes = passages.set_index("passage_id")[colonne]
    parts = {}
    for s in ("train", "dev", "test"):
        m = pd.read_csv(manifests / f"{experience}_{s}.csv")
        m["texte"] = textes.loc[m["passage_id"]].to_numpy()
        parts[s] = m
    return parts


def traits_m2(pipeline, n=30):
    """Traits (mots ou sous-mots) les plus discriminants de M2 ou M5, pour chaque classe."""
    noms = pipeline.named_steps["tfidf"].get_feature_names_out()
    coefs = pipeline.named_steps["clf"].coef_[0]          # positif = MSA (2e classe)
    ordre = np.argsort(coefs)
    return pd.DataFrame({
        "rang": list(range(1, n + 1)) * 2,
        "classe": ["CA"] * n + ["MSA"] * n,
        "trait": list(noms[ordre[:n]]) + list(noms[ordre[::-1][:n]]),
        "poids": list(coefs[ordre[:n]]) + list(coefs[ordre[::-1][:n]]),
    })


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--passages", default="data/processed/passages.parquet")
    p.add_argument("--manifests", default="manifests")
    p.add_argument("--experience", default="E1B", help="prefixe des manifestes (E1A, E1B)")
    p.add_argument("--texte", default="text_clean",
                   help="colonne de texte (text_clean, text_nopunct) ou text_norm (orthographe normalisee)")
    p.add_argument("--modeles", nargs="+", default=["M0", "M1", "M2"])
    p.add_argument("--out", default="results")
    args = p.parse_args()

    nom = args.experience + ("" if args.texte == "text_clean" else "_" + args.texte)
    out_m = Path(args.out) / "metrics"
    out_p = Path(args.out) / "predictions"
    out_m.mkdir(parents=True, exist_ok=True)
    out_p.mkdir(parents=True, exist_ok=True)

    if args.texte == "text_norm":
        passages = pd.read_parquet(args.passages, columns=["passage_id", "text_clean"])
        passages["text_norm"] = passages["text_clean"].map(normaliser)
    else:
        passages = pd.read_parquet(args.passages, columns=["passage_id", args.texte])
    parts = charger(passages, Path(args.manifests), args.experience, args.texte)
    tr, dev, te = parts["train"], parts["dev"], parts["test"]
    print(f"{nom} : {len(tr)} entrainement, {len(dev)} validation, {len(te)} test")

    resultats = {}
    for modele in args.modeles:
        t0 = time.time()
        if modele == "M0":
            for strategie in ("most_frequent", "stratified"):
                clf = DummyClassifier(strategy=strategie, random_state=42).fit(tr["texte"], tr["label_auto"])
                pred = clf.predict(te["texte"])
                r = mesures(te["label_auto"], pred)
                resultats[f"M0_{strategie}"] = r
                print(f"  M0 {strategie:13s} F1 macro test = {r['f1_macro']:.3f}")
            continue

        # choix de C sur la validation
        scores_dev = {}
        for c in VALEURS_C:
            pipe = construire(modele, c).fit(tr["texte"], tr["label_auto"])
            scores_dev[c] = f1_score(dev["label_auto"], pipe.predict(dev["texte"]), average="macro")
        meilleur_c = max(scores_dev, key=scores_dev.get)
        pipe = construire(modele, meilleur_c).fit(tr["texte"], tr["label_auto"])

        pred = pipe.predict(te["texte"])
        r = mesures(te["label_auto"], pred)
        r["ic95_f1_macro"] = bootstrap_auteurs(te["label_auto"], pred, te["author_id"])
        r["C"] = meilleur_c
        r["f1_dev_par_C"] = {str(k): v for k, v in scores_dev.items()}
        r["duree_s"] = round(time.time() - t0, 1)
        resultats[modele] = r
        print(f"  {modele} C={meilleur_c:<4} F1 macro test = {r['f1_macro']:.3f} "
              f"[{r['ic95_f1_macro'][0]:.3f} ; {r['ic95_f1_macro'][1]:.3f}]  ({r['duree_s']} s)")

        pd.DataFrame({"passage_id": te["passage_id"], "author_id": te["author_id"],
                      "label": te["label_auto"], "pred": pred}
                     ).to_csv(out_p / f"{nom}_{modele}.csv", index=False)
        if modele in ("M2", "M5"):
            traits_m2(pipe).to_csv(out_m / f"{nom}_{modele}_traits.csv", index=False)

    # on garde les resultats des modeles qui n'ont pas ete relances
    chemin = out_m / f"{nom}.json"
    if chemin.exists():
        resultats = {**json.load(open(chemin, encoding="utf-8")), **resultats}
    with open(chemin, "w", encoding="utf-8") as f:
        json.dump(resultats, f, ensure_ascii=False, indent=2, default=float)


if __name__ == "__main__":
    main()
