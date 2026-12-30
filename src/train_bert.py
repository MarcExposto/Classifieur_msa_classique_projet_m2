"""Modeles pre-entraines M3 et M4 (CAMeLBERT), a lancer sur GPU (Colab).

M3 : CAMeLBERT-MSA (pre-entraine sur de l'arabe moderne)
M4 : CAMeLBERT-CA  (pre-entraine sur de l'arabe classique)

Chaque modele est affine (fine-tuning) pour la classification CA / MSA. Le nombre
d'epoques est choisi sur la validation (on garde l'epoque qui a le meilleur F1 macro) ;
le test ne sert qu'a la note finale. Le taux d'apprentissage est fixe (2e-5).

Trois taches, sur le fichier produit par export_bert.py :
- E1B : entrainement complet E1-B ; test E1-B, puis test sur chaque genre de E3
        (comparable a la colonne « modele complet » de E3 pour M1) ;
- E5  : courbe d'apprentissage, memes tailles et memes graines que learning_curve.py ;
- E3  : un modele par genre, teste sur chaque genre.

Usage :
    python src/train_bert.py --modele M3 --tache E1B
    python src/train_bert.py --modele M4 --tache E5
"""

import argparse
import gc
import json
import shutil
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from transformers import (AutoModelForSequenceClassification, AutoTokenizer, DataCollatorWithPadding,
                          Trainer, TrainingArguments)

from evaluate import CLASSES, bootstrap_auteurs, f1_score, mesures

MODELES = {"M3": "CAMeL-Lab/bert-base-arabic-camelbert-msa",
           "M4": "CAMeL-Lab/bert-base-arabic-camelbert-ca"}
TAILLES = [100, 250, 500, 1000, 3000, 10000]   # comme learning_curve.py
GRAINES_PETITES_TAILLES = [42, 123, 2026]


class Passages(torch.utils.data.Dataset):
    def __init__(self, df, tokenizer, longueur):
        self.enc = tokenizer(list(df["texte"]), truncation=True, max_length=longueur)
        self.labels = [CLASSES.index(l) for l in df["label_auto"]]

    def __len__(self):
        return len(self.labels)

    def __getitem__(self, i):
        item = {k: v[i] for k, v in self.enc.items()}
        item["labels"] = self.labels[i]
        return item


def f1_validation(sortie):
    pred = np.argmax(sortie.predictions, axis=1)
    return {"f1": f1_score(sortie.label_ids, pred, average="macro")}


def nb_epoques(n_par_classe):
    """Plus d'epoques pour les petits entrainements (sinon trop peu de pas)."""
    if n_par_classe <= 1000:
        return 10
    if n_par_classe <= 3000:
        return 5
    return 3


def affiner(nom, tokenizer, tr, dev, args, seed):
    """Affine le modele et renvoie le Trainer avec la meilleure epoque (F1 sur la validation)."""
    shutil.rmtree(args.tmp, ignore_errors=True)   # pas de reste d'un entrainement precedent
    torch.manual_seed(seed)
    modele = AutoModelForSequenceClassification.from_pretrained(nom, num_labels=2)
    n = int(tr["label_auto"].value_counts().min())
    pas = -(-len(tr) // (args.batch * args.accumulation)) * nb_epoques(n)
    reglages = TrainingArguments(
        output_dir=args.tmp, seed=seed,
        num_train_epochs=nb_epoques(n), learning_rate=2e-5, warmup_steps=int(0.1 * pas), weight_decay=0.01,
        per_device_train_batch_size=args.batch, per_device_eval_batch_size=args.batch * 2,
        gradient_accumulation_steps=args.accumulation,
        eval_strategy="epoch", save_strategy="epoch", save_total_limit=1,
        load_best_model_at_end=True, metric_for_best_model="f1",
        fp16=torch.cuda.is_available(), report_to="none", logging_strategy="epoch",
        torch_empty_cache_steps=50)   # evite que la memoire du GPU se remplisse peu a peu
    trainer = Trainer(model=modele, args=reglages,
                      train_dataset=Passages(tr, tokenizer, args.longueur),
                      eval_dataset=Passages(dev, tokenizer, args.longueur),
                      data_collator=DataCollatorWithPadding(tokenizer, pad_to_multiple_of=16),
                      compute_metrics=f1_validation)
    trainer.train()
    journal = [l for l in trainer.state.log_history if "eval_f1" in l]
    return trainer, {"epoques": nb_epoques(n), "f1_dev_par_epoque": [round(l["eval_f1"], 4) for l in journal]}


def liberer():
    """Vide la memoire du GPU entre deux modeles (carte NVIDIA ou GPU de Mac)."""
    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
    elif torch.backends.mps.is_available():
        torch.mps.empty_cache()


def predire(trainer, df, tokenizer, longueur):
    sortie = trainer.predict(Passages(df, tokenizer, longueur))
    return np.array(CLASSES)[np.argmax(sortie.predictions, axis=1)]


def noter(trainer, df, tokenizer, longueur, n_tirages=1000):
    pred = predire(trainer, df, tokenizer, longueur)
    r = mesures(df["label_auto"], pred)
    r["ic95_f1_macro"] = bootstrap_auteurs(df["label_auto"], pred, df["author_id"], n_tirages=n_tirages)
    r["auteurs"] = df.groupby("label_auto")["author_id"].nunique().to_dict()
    return r, pred


def sous_ensemble(df, n, seed):
    """n passages par classe (meme tirage que learning_curve.py)."""
    return pd.concat([g.sample(frac=1, random_state=seed).head(n) for _, g in df.groupby("label_auto")])


def ecrire(chemin, contenu):
    Path(chemin).parent.mkdir(parents=True, exist_ok=True)
    with open(chemin, "w", encoding="utf-8") as f:
        json.dump(contenu, f, ensure_ascii=False, indent=2, default=float)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--donnees", default="data/processed/donnees_bert.parquet")
    p.add_argument("--modele", choices=list(MODELES), required=True)
    p.add_argument("--tache", choices=["E1B", "E5", "E3"], required=True)
    p.add_argument("--longueur", type=int, default=256, help="nombre maximal de sous-mots")
    p.add_argument("--batch", type=int, default=32)
    p.add_argument("--accumulation", type=int, default=1,
                   help="lots additionnes avant chaque mise a jour (--batch 8 --accumulation 2 = lots de 16, "
                        "avec moins de memoire)")
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--tmp", default="/tmp/bert")
    p.add_argument("--out", default="results")
    p.add_argument("--limite", type=int, default=0, help="test rapide : n passages par partition")
    p.add_argument("--un-modele", action="store_true",
                   help="E3 et E5 : entrainer un seul modele puis s'arreter (code 10 s'il en reste) ; "
                        "on relance le script jusqu'au bout, la memoire du GPU est ainsi videe entre deux modeles")
    args = p.parse_args()

    nom = MODELES[args.modele]
    tokenizer = AutoTokenizer.from_pretrained(nom)
    d = pd.read_parquet(args.donnees)
    if args.limite:
        d = d.groupby(["jeu", "split", "genre", "label_auto"], dropna=False).head(args.limite)
    e1b = {s: d[(d["jeu"] == "E1B") & (d["split"] == s)].reset_index(drop=True) for s in ("train", "dev", "test")}
    e3 = {s: d[(d["jeu"] == "E3") & (d["split"] == s)].reset_index(drop=True) for s in ("train", "dev", "test")}
    genres = sorted(e3["test"]["genre"].unique())
    out_m = Path(args.out) / "metrics"

    # part des passages coupes par la limite de longueur
    longueurs = [len(x) for x in tokenizer(list(e1b["test"]["texte"]))["input_ids"]]
    coupes = float(np.mean(np.array(longueurs) > args.longueur))
    print(f"{nom} : sous-mots par passage (test) : mediane {np.median(longueurs):.0f}, "
          f"max {max(longueurs)} ; coupes a {args.longueur} : {coupes:.1%}")
    commun = {"modele": args.modele, "nom": nom, "longueur_max": args.longueur,
              "part_passages_coupes": round(coupes, 4), "taux_apprentissage": 2e-5}

    if args.tache == "E1B":
        t0 = time.time()
        trainer, journal = affiner(nom, tokenizer, e1b["train"], e1b["dev"], args, args.seed)
        r, pred = noter(trainer, e1b["test"], tokenizer, args.longueur)
        r.update(commun, **journal, duree_s=round(time.time() - t0, 1))
        print(f"{args.modele} E1-B : F1 macro test = {r['f1_macro']:.3f} "
              f"[{r['ic95_f1_macro'][0]:.3f} ; {r['ic95_f1_macro'][1]:.3f}]")
        te = e1b["test"]
        Path(args.out, "predictions").mkdir(parents=True, exist_ok=True)
        pd.DataFrame({"passage_id": te["passage_id"], "author_id": te["author_id"],
                      "label": te["label_auto"], "pred": pred}
                     ).to_csv(Path(args.out, "predictions", f"E1B_{args.modele}.csv"), index=False)
        # le meme modele, teste sur chaque genre (partitions E3)
        r["test_par_genre_E3"] = {}
        for g in genres:
            rg, _ = noter(trainer, e3["test"][e3["test"]["genre"] == g], tokenizer, args.longueur)
            r["test_par_genre_E3"][g] = rg
            print(f"  {g} : {rg['f1_macro']:.3f} [{rg['ic95_f1_macro'][0]:.3f} ; {rg['ic95_f1_macro'][1]:.3f}]")
        ecrire(out_m / f"E1B_{args.modele}.json", r)

    elif args.tache == "E5":
        # validation reduite (1 000 passages par classe) pour que les petites tailles restent rapides
        dev = sous_ensemble(e1b["dev"], 1000, args.seed)
        chemin = out_m / f"E5_bert_{args.modele}.json"
        # reprise : on garde les modeles deja entraines (sauf le point final, ajoute a la fin)
        lignes = json.load(open(chemin, encoding="utf-8")) if chemin.exists() else []
        lignes = [l for l in lignes if "epoques" in l]
        faits = {(l["par_classe"], l["graine"]) for l in lignes}
        for n in TAILLES:
            for seed in (GRAINES_PETITES_TAILLES if n <= 1000 else [42]):
                if (n, seed) in faits:
                    continue
                sub = sous_ensemble(e1b["train"], n, seed)
                trainer, journal = affiner(nom, tokenizer, sub, dev, args, seed)
                r, _ = noter(trainer, e1b["test"], tokenizer, args.longueur, n_tirages=300)
                lignes.append({"modele": args.modele, "par_classe": n, "graine": seed,
                               "auteurs_train": int(sub["author_id"].nunique()), **journal,
                               "f1_macro": r["f1_macro"], "ic95_bas": r["ic95_f1_macro"][0],
                               "ic95_haut": r["ic95_f1_macro"][1]})
                print(f"{args.modele} n={n:>6} graine={seed:<5} F1={r['f1_macro']:.3f}", flush=True)
                del trainer
                liberer()
                ecrire(chemin, lignes)   # sauvegarde apres chaque modele
                if args.un_modele:
                    sys.exit(10)
        # point final : l'entrainement complet, repris de la tache E1B s'il existe
        complet = out_m / f"E1B_{args.modele}.json"
        if complet.exists():
            rc = json.load(open(complet, encoding="utf-8"))
            lignes.append({"modele": args.modele, "par_classe": len(e1b["train"]) // 2, "graine": args.seed,
                           "auteurs_train": int(e1b["train"]["author_id"].nunique()),
                           "f1_macro": rc["f1_macro"], "ic95_bas": rc["ic95_f1_macro"][0],
                           "ic95_haut": rc["ic95_f1_macro"][1]})
            ecrire(chemin, lignes)

    else:  # E3
        chemin = out_m / f"E3_genre_{args.modele}.json"
        # reprise : on garde les genres deja faits
        res = json.load(open(chemin, encoding="utf-8")) if chemin.exists() else {**commun, "entraine_sur_un_genre": {}}
        for g in genres:
            if g in res["entraine_sur_un_genre"]:
                continue
            tr_g = e3["train"][e3["train"]["genre"] == g]
            dev_g = e3["dev"][e3["dev"]["genre"] == g]
            trainer, journal = affiner(nom, tokenizer, tr_g, dev_g, args, args.seed)
            res["entraine_sur_un_genre"][g] = {"n_train_par_classe": len(tr_g) // 2, **journal, "test": {}}
            for h in genres:
                rh, _ = noter(trainer, e3["test"][e3["test"]["genre"] == h], tokenizer, args.longueur)
                res["entraine_sur_un_genre"][g]["test"][h] = {
                    "f1_macro": rh["f1_macro"], "ic95": rh["ic95_f1_macro"], "auteurs": rh["auteurs"]}
            print(g, {h: round(v["f1_macro"], 3) for h, v in res["entraine_sur_un_genre"][g]["test"].items()},
                  flush=True)
            del trainer
            liberer()
            ecrire(chemin, res)
            if args.un_modele:
                sys.exit(10)


if __name__ == "__main__":
    main()
