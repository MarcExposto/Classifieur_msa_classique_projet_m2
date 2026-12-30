"""Variation des scores d'une partition a l'autre (limite 1.5).

Refait les partitions E1-B et E1-A avec d'autres graines (src/split_dataset.py --seed),
reentraine M1 et M2 (src/train_classic.py) et resume les scores, avec ceux de la
graine 42 (resultats principaux). Les partitions et les resultats de chaque graine
vont dans data/interim/graines/ (non suivi par Git) ; seul le resume est garde.

Usage :
    python src/graines_partition.py --graines 1 2 3 4
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path

import numpy as np


def lancer(*commande):
    print(" ".join(commande), flush=True)
    subprocess.run([sys.executable, *commande], check=True)


def scores(dossier, experience, modeles):
    d = json.load(open(Path(dossier) / "metrics" / f"{experience}.json", encoding="utf-8"))
    return {m: {"f1_macro": d[m]["f1_macro"], "ic95": d[m].get("ic95_f1_macro"),
                "rappel_CA": d[m]["par_classe"]["CA"]["rappel"],
                "rappel_MSA": d[m]["par_classe"]["MSA"]["rappel"], "C": d[m].get("C")}
            for m in modeles}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--graines", type=int, nargs="+", default=[1, 2, 3, 4])
    p.add_argument("--modeles", nargs="+", default=["M1", "M2"])
    p.add_argument("--travail", default="data/interim/graines")
    p.add_argument("--out", default="results/metrics/E1_graines.json")
    args = p.parse_args()

    resultats = {"graine_42": {e: scores("results", e, args.modeles) for e in ("E1B", "E1A")}}
    for g in args.graines:
        dossier = Path(args.travail) / f"graine_{g}"
        lancer("src/split_dataset.py", "--seed", str(g), "--out", str(dossier / "manifests"))
        for e in ("E1B", "E1A"):
            lancer("src/train_classic.py", "--experience", e, "--manifests", str(dossier / "manifests"),
                   "--modeles", *args.modeles, "--out", str(dossier))
        resultats[f"graine_{g}"] = {e: scores(dossier, e, args.modeles) for e in ("E1B", "E1A")}

    resume = {}
    for e in ("E1B", "E1A"):
        for m in args.modeles:
            f1 = np.array([r[e][m]["f1_macro"] for r in resultats.values()])
            resume[f"{e}_{m}"] = {"moyenne": float(f1.mean()), "ecart_type": float(f1.std(ddof=1)),
                                  "min": float(f1.min()), "max": float(f1.max()), "n_graines": len(f1)}
    for m in args.modeles:
        ecart = np.array([r["E1A"][m]["f1_macro"] - r["E1B"][m]["f1_macro"] for r in resultats.values()])
        resume[f"ecart_E1A_moins_E1B_{m}"] = {"moyenne": float(ecart.mean()), "min": float(ecart.min()),
                                              "max": float(ecart.max())}
    for k, v in resume.items():
        print(k, {a: round(b, 3) if isinstance(b, float) else b for a, b in v.items()})

    with open(args.out, "w", encoding="utf-8") as f:
        json.dump({"resume": resume, "par_graine": resultats}, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
