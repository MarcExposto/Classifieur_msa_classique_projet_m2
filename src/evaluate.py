"""Mesures d'evaluation communes a tous les modeles.

- F1 macro (mesure principale), exactitude, precision / rappel / F1 par classe ;
- matrice de confusion ;
- intervalle de confiance a 95 % par bootstrap groupe par auteur :
  on tire les auteurs du test avec remise (et tous leurs passages), pour tenir
  compte du fait que les passages d'un meme auteur ne sont pas independants.
"""

import numpy as np
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_recall_fscore_support

CLASSES = ["CA", "MSA"]


def mesures(y_vrai, y_pred):
    y_vrai, y_pred = np.asarray(y_vrai), np.asarray(y_pred)
    p, r, f, n = precision_recall_fscore_support(y_vrai, y_pred, labels=CLASSES, zero_division=0)
    return {
        "f1_macro": f1_score(y_vrai, y_pred, labels=CLASSES, average="macro", zero_division=0),
        "exactitude": accuracy_score(y_vrai, y_pred),
        "par_classe": {c: {"precision": p[i], "rappel": r[i], "f1": f[i], "n": int(n[i])}
                       for i, c in enumerate(CLASSES)},
        "confusion": confusion_matrix(y_vrai, y_pred, labels=CLASSES).tolist(),
    }


def bootstrap_auteurs(y_vrai, y_pred, auteurs, n_tirages=1000, seed=42):
    """Intervalle de confiance a 95 % du F1 macro, en reechantillonnant les auteurs."""
    y_vrai, y_pred, auteurs = map(np.asarray, (y_vrai, y_pred, auteurs))
    rng = np.random.default_rng(seed)
    uniques = np.unique(auteurs)
    index = {a: np.flatnonzero(auteurs == a) for a in uniques}
    scores = []
    for _ in range(n_tirages):
        tirage = rng.choice(uniques, size=len(uniques), replace=True)
        idx = np.concatenate([index[a] for a in tirage])
        scores.append(f1_score(y_vrai[idx], y_pred[idx], labels=CLASSES, average="macro", zero_division=0))
    return float(np.percentile(scores, 2.5)), float(np.percentile(scores, 97.5))
