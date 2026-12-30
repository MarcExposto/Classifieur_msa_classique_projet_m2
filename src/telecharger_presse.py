"""Echantillon du corpus de presse Abu El-Khair (test externe MSA, experience E4).

Le corpus complet (5,2 millions d'articles de 10 journaux, 8 Go) est sur Hugging Face
(MohamedRashad/arabic-billion-words). On n'en lit qu'un echantillon, par paquets
d'articles tires a des positions au hasard, avec le service de lecture de Hugging Face.
Le journal est deduit de l'adresse de l'article.

Usage :
    python src/telecharger_presse.py --out data/raw/abuelkhair/echantillon.parquet
"""

import argparse
import json
import random
import time
import urllib.request
from pathlib import Path
from urllib.parse import urlparse

import pandas as pd

JEU = "MohamedRashad/arabic-billion-words"
SERVICE = "https://datasets-server.huggingface.co/rows"
JOURNAUX = {   # domaine de l'adresse -> (journal, pays)
    "alittihad": ("Alittihad", "Emirats"), "almasryalyoum": ("Almasryalyoum", "Egypte"),
    "almustaqbal": ("Almustaqbal", "Liban"), "alqabas": ("Alqabas", "Koweit"),
    "echoroukonline": ("Echoroukonline", "Algerie"), "alriyadh": ("Ryiadh", "Arabie saoudite"),
    "sabanews": ("Sabanews", "Yemen"), "alyaum": ("SaudiYoum", "Arabie saoudite"),
    "tishreen": ("Techreen", "Syrie"), "youm7": ("Youm7", "Egypte"),
}


def lire(offset, n):
    url = f"{SERVICE}?dataset={JEU}&config=default&split=train&offset={offset}&length={n}"
    with urllib.request.urlopen(url, timeout=60) as r:
        return json.load(r)


def journal(adresse):
    hote = urlparse(str(adresse)).netloc.lower()
    for cle, valeur in JOURNAUX.items():
        if cle in hote:
            return valeur
    return (hote or "inconnu", "inconnu")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out", default="data/raw/abuelkhair/echantillon.parquet")
    p.add_argument("--paquets", type=int, default=200)
    p.add_argument("--taille", type=int, default=25, help="articles par paquet")
    p.add_argument("--seed", type=int, default=42)
    args = p.parse_args()

    total = lire(0, 1)["num_rows_total"]
    rng = random.Random(args.seed)
    positions = sorted(rng.sample(range(total - args.taille), args.paquets))
    lignes = []
    for k, pos in enumerate(positions, 1):
        for essai in range(6):   # le service limite le nombre de requetes : on attend de plus en plus
            try:
                rows = lire(pos, args.taille)["rows"]
                break
            except Exception as e:
                print(f"  position {pos} : {e}, nouvel essai")
                time.sleep(30 * (essai + 1))
        else:
            raise SystemExit(f"position {pos} illisible : relancer plus tard")
        for r in rows:
            nom, pays = journal(r["row"]["url"])
            lignes.append({"position": r["row_idx"], "journal": nom, "pays": pays,
                           "url": r["row"]["url"], "date": r["row"]["date"],
                           "titre": r["row"]["head_line"], "texte": r["row"]["text"]})
        if k % 20 == 0:
            print(f"{k}/{len(positions)} paquets, {len(lignes)} articles")
        time.sleep(1)

    df = pd.DataFrame(lignes).drop_duplicates("position")
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(args.out, index=False)
    print(df.groupby(["journal", "pays"]).size().to_string())


if __name__ == "__main__":
    main()
