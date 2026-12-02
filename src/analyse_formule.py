"""Poids de la formule de benediction chiite dans les donnees et les erreurs (D13).

La formule « صلى الله عليه وآله وسلم » (et ses variantes avec « وآله ») est surtout
employee dans les textes chiites. On mesure :
- la part des passages qui la contiennent, par classe et par partition ;
- les resultats du modele sur les passages avec et sans formule ;
- la part des erreurs qui touchent des passages avec formule.

Usage :
    python src/analyse_formule.py --modele M1
"""

import argparse
import json
from pathlib import Path

import pandas as pd

RE_FORMULE = r"(?:عليه|عليهم|عليها)\s+وآله|وآله\s+وسلم"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--passages", default="data/processed/passages.parquet")
    p.add_argument("--experience", default="E1B")
    p.add_argument("--modele", default="M1")
    p.add_argument("--out", default="results/metrics")
    args = p.parse_args()

    textes = pd.read_parquet(args.passages, columns=["passage_id", "text_clean"]).set_index("passage_id")
    pred = pd.read_csv(f"results/predictions/{args.experience}_{args.modele}.csv")
    pred["formule"] = textes.loc[pred["passage_id"], "text_clean"].str.contains(RE_FORMULE).to_numpy()
    pred["correct"] = pred["label"] == pred["pred"]

    res = {"experience": args.experience, "modele": args.modele}

    # presence de la formule par classe, dans l'entrainement et le test
    presence = {}
    for s in ("train", "test"):
        m = pd.read_csv(f"manifests/{args.experience}_{s}.csv")
        f = textes.loc[m["passage_id"], "text_clean"].str.contains(RE_FORMULE).to_numpy()
        presence[s] = m.assign(f=f).groupby("label_auto")["f"].mean().round(4).to_dict()
    res["part_passages_avec_formule"] = presence

    # resultats du modele avec / sans formule, par classe
    detail = (pred.groupby(["label", "formule"])["correct"]
                  .agg(passages="size", taux_correct="mean").round(4).reset_index())
    res["resultats_avec_sans_formule"] = detail.to_dict(orient="records")

    # part des erreurs expliquees par la formule
    erreurs = pred[~pred["correct"]]
    res["erreurs_total"] = int(len(erreurs))
    res["erreurs_avec_formule"] = int(erreurs["formule"].sum())
    res["erreurs_CA_predit_MSA_avec_formule"] = int(((erreurs["label"] == "CA") & erreurs["formule"]).sum())
    res["erreurs_CA_predit_MSA"] = int((erreurs["label"] == "CA").sum())

    Path(args.out).mkdir(parents=True, exist_ok=True)
    with open(Path(args.out) / f"{args.experience}_{args.modele}_formule.json", "w", encoding="utf-8") as fh:
        json.dump(res, fh, ensure_ascii=False, indent=2, default=float)

    print("Part des passages avec formule :", presence)
    print(detail.to_string(index=False))
    print(f"Erreurs : {res['erreurs_total']}, dont {res['erreurs_avec_formule']} avec formule ; "
          f"CA classés MSA : {res['erreurs_CA_predit_MSA']}, dont {res['erreurs_CA_predit_MSA_avec_formule']} avec formule")


if __name__ == "__main__":
    main()
