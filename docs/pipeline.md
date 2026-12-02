# Chaîne de traitement

Ce document décrit les étapes du système, dans l'ordre, avec les commandes pour les relancer.
Les raisons des choix sont dans `docs/decisions.md` (références D01, D02…), et les termes techniques sont expliqués dans `docs/glossaire.md`.

## Vue d'ensemble

```
Métadonnées OpenITI ──► 1. Audit ──► 2. Sélection des œuvres ──► 3. Passages ──► 4. Partitions ──► 5. Modèles
   (Zenodo)              chiffres      manifests/works.csv        parquet        manifests/E1*      (à venir)
```

| Étape | Script | Entrée | Sortie | Décisions |
|---|---|---|---|---|
| 0. Données | — | Zenodo | `data/raw/` | D01, D02 |
| 1. Audit | `src/audit_corpus.py` | métadonnées | `results/audit/` | — |
| 2. Sélection | `src/select_works.py` | métadonnées | `manifests/works.csv` | D03 à D06 |
| 3. Passages | `src/build_passages.py` | archive zip + `works.csv` | `data/processed/passages.parquet` | D07 à D09 |
| 4. Partitions | `src/split_dataset.py` | `passages.parquet` | `manifests/E1A_*.csv`, `manifests/E1B_*.csv` | D10 |

## 0. Installation et données

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt

mkdir -p data/raw
curl -L -o data/raw/OpenITI_metadata_2025-1-9_pri.tsv \
  https://zenodo.org/api/records/18613982/files/OpenITI_metadata_2025-1-9_pri.tsv/content
curl -L -o data/raw/OpenITI-pri-data_v9.zip \
  https://zenodo.org/api/records/18613982/files/OpenITI-pri-data_v9.zip/content
```

L'archive fait 2,9 Go (11 Go décompressée). Elle n'est pas décompressée : les scripts lisent les fichiers directement dans le zip. Le dossier `data/` est exclu de Git (licence CC BY-NC-SA, on ne redistribue pas les textes).

## 1. Audit des métadonnées

```bash
.venv/bin/python src/audit_corpus.py --meta data/raw/OpenITI_metadata_2025-1-9_pri.tsv --out results/audit
```

Compte les auteurs, œuvres et mots par classe selon la date de décès de l'auteur (CA avant 1200 H, transition de 1200 à 1350 H, MSA après 1350 H). Résumé et commentaires : `results/audit/corpus_audit.md`.

## 2. Sélection des œuvres et étiquetage

```bash
.venv/bin/python src/select_works.py --meta data/raw/OpenITI_metadata_2025-1-9_pri.tsv --out manifests/works.csv
```

Donne à chaque œuvre une étiquette (`CA`, `MSA`) ou un motif d'exclusion :

| Motif | Explication |
|---|---|
| `transition` | auteur mort entre 1200 et 1350 H |
| `ocr_non_corrige` | texte issu d'une reconnaissance optique non relue |
| `manuscrit` | transcription de manuscrit, sans date d'auteur |
| `auteur_collectif_ou_institution` | collectif, anonyme, institution ou site web (date conventionnelle 1450 H) |
| `auteur_classique_dans_metadonnees` | texte classique rangé sous le nom d'un éditeur moderne |

Résultat : 2 240 auteurs CA et 566 auteurs MSA.

## 3. Nettoyage et découpage en passages

```bash
.venv/bin/python src/build_passages.py --zip data/raw/OpenITI-pri-data_v9.zip \
  --works manifests/works.csv --out data/processed/passages.parquet
```

Pour chaque œuvre retenue :

1. **Retrait du balisage OpenITI** : en-tête, pages (`PageV01P001`), jalons (`ms12`), étiquettes (`@QB@`), séparateurs de vers (`%~%`), titres (`###`).
2. **Retrait des ajouts éditoriaux** : chiffres, appels de note `(1)`, références `[الحج: 52]`, lettres latines, crochets, accolades, guillemets, noms de mètres poétiques.
3. **Normalisation** : Unicode NFKC, suppression des ḥarakāt et du tatweel.
4. **Découpage** : passages de 100 mots consécutifs à l'intérieur d'une même section ; on ignore les 5 % du début et de la fin de l'œuvre ; 30 passages au plus par œuvre, tirés au hasard.

Colonnes principales du fichier produit :

| Colonne | Contenu |
|---|---|
| `passage_id` | identifiant de version OpenITI + `#` + position du premier mot |
| `author_id`, `work_id`, `version_id` | origine du passage |
| `author_death_h` | date de décès de l'auteur (hégire) |
| `label_auto` | `CA` ou `MSA` |
| `text_clean` | texte nettoyé, avec ponctuation (version principale) |
| `text_nopunct` | même texte sans ponctuation (expérience E2) |

Test rapide sur quelques œuvres : ajouter `--limite 20`.

## 4. Partitions

```bash
.venv/bin/python src/split_dataset.py --passages data/processed/passages.parquet --out manifests
```

1. Suppression des passages au texte identique.
2. 100 passages au plus par auteur.
3. **E1-B** : auteurs répartis 70 / 15 / 15 (entraînement / validation / test), aucun auteur ni aucune œuvre partagé.
4. Autant de passages CA que MSA dans chaque partition.
5. **E1-A** : mêmes passages, répartis au hasard (auteurs partagés), pour mesurer le biais d'auteur.

Les fichiers `manifests/E1A_*.csv` et `manifests/E1B_*.csv` ne contiennent que des identifiants : ils peuvent être publiés.

Résultat sur le corpus complet (200 276 passages, 54 doublons supprimés) :

| Partition | Passages CA | Passages MSA | Auteurs CA | Auteurs MSA |
|---|---:|---:|---:|---:|
| Entraînement | 20 655 | 20 655 | 1 531 | 396 |
| Validation | 4 660 | 4 660 | 326 | 85 |
| Test | 4 395 | 4 395 | 326 | 85 |

## 5. Modèles et évaluation

À venir : M0 (baseline naïve), M1 (n-grammes de caractères + SVM), M2 (n-grammes de mots + régression logistique), M3 et M4 (CAMeLBERT).

## Reproductibilité

- Version d'OpenITI fixée : 2025.1.9.
- Graine aléatoire : 42 partout (`--seed`).
- Relancer les étapes 1 à 4 dans l'ordre redonne les mêmes fichiers.
