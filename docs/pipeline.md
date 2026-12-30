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
| 5. Modèles simples, E1 | `src/train_classic.py`, `src/evaluate.py` | passages + manifestes | `results/metrics/`, `results/predictions/` | D12, D13 |
| 6. Courbe d'apprentissage, E5 | `src/learning_curve.py`, `src/plot_learning_curve.py` | passages + manifestes E1-B | `results/metrics/E5_classic.json`, `results/figures/` | — |
| 9. CAMeLBERT (M3, M4) | `src/export_bert.py`, `src/train_bert.py`, `notebooks/camelbert_colab.ipynb` | passages + manifestes | `results/metrics/*_M3*`, `*_M4*` | — |
| 10. Test externe, E4 | `src/telecharger_presse.py`, `src/external_test.py` | KSUCCA, presse Abu El-Khair, passages + manifestes E1-B | `results/metrics/E4_ksucca_presse.json`, `results/predictions/E4_ksucca_presse.csv` | D15, D16 |
| 11. Variation selon la partition | `src/graines_partition.py` | passages + `split_dataset.py`, `train_classic.py` | `results/metrics/E1_graines.json` | — |
| 12. Quasi-doublons | `src/quasi_doublons.py` | passages + manifestes E1-B + prédictions | `results/metrics/E1B_quasi_doublons.json` | D10 |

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
| `texte_ancien_sous_editeur_moderne` | même problème, repéré à la lecture ; liste dans `manifests/exclusions_manuelles.csv` (D14) |

Résultat : 2 240 auteurs CA et 551 auteurs MSA.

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

0. Retrait des passages des œuvres exclues après coup (celles qui n'ont plus d'étiquette dans `works.csv`, D14).
1. Suppression des passages au texte identique.
2. 100 passages au plus par auteur.
3. **E1-B** : auteurs répartis 70 / 15 / 15 (entraînement / validation / test), aucun auteur ni aucune œuvre partagé.
4. Autant de passages CA que MSA dans chaque partition.
5. **E1-A** : mêmes passages, répartis au hasard (auteurs partagés), pour mesurer le biais d'auteur.

Les fichiers `manifests/E1A_*.csv` et `manifests/E1B_*.csv` ne contiennent que des identifiants : ils peuvent être publiés.

Résultat sur le corpus complet (200 255 passages construits, 780 retirés par D14, 62 doublons supprimés) :

| Partition | Passages CA | Passages MSA | Auteurs CA | Auteurs MSA |
|---|---:|---:|---:|---:|
| Entraînement | 20 202 | 20 202 | 1 523 | 386 |
| Validation | 4 788 | 4 788 | 326 | 83 |
| Test | 4 108 | 4 108 | 328 | 82 |

## 5. Modèles simples et expérience E1

```bash
.venv/bin/python src/train_classic.py --experience E1B
.venv/bin/python src/train_classic.py --experience E1A
```

Entraîne et évalue les modèles simples (par défaut M0, M1 et M2) :

- **M0** : baseline naïve (toujours la même classe, ou au hasard) ;
- **M1** : n-grammes de 2 à 5 caractères, pondération TF-IDF, SVM linéaire ;
- **M2** : mots et paires de mots, pondération TF-IDF, régression logistique ;
- **M5** (à lancer avec `--modeles M5`) : comme M2, mais sur les sous-mots WordPiece du vocabulaire de CAMeLBERT (bibliothèque `transformers`, sans GPU).

Le paramètre de régularisation C (0,1 ; 1 ; 10) est choisi sur la validation ; le test ne sert qu'à la note finale. Les mesures sont calculées par `src/evaluate.py` : F1 macro, exactitude, précision et rappel par classe, matrice de confusion, et intervalle de confiance à 95 % par bootstrap groupé par auteur (on tire des auteurs avec remise, avec tous leurs passages).

Sorties :

| Fichier | Contenu |
|---|---|
| `results/metrics/E1A.json`, `E1B.json` | scores de chaque modèle |
| `results/predictions/E1B_M1.csv`… | réponse du modèle pour chaque passage du test (sans le texte) |
| `results/metrics/E1B_M2_traits.csv`, `E1B_M5_traits.csv` | les 30 mots (M2) ou sous-mots (M5) les plus typiques de chaque classe |

Relancer un seul modèle (par exemple `--modeles M5`) ajoute ses résultats au fichier JSON sans effacer ceux des autres.

**Expérience E2 (sans ponctuation)** :

```bash
.venv/bin/python src/train_classic.py --experience E1B --texte text_nopunct
```

Même chose sur la colonne `text_nopunct`. Les fichiers produits portent le suffixe `_text_nopunct` (`results/metrics/E1B_text_nopunct.json`…) et n'écrasent pas ceux de E1.

**Variante avec orthographe normalisée (D11)** :

```bash
.venv/bin/python src/train_classic.py --experience E1B --texte text_norm --modeles M1 M2 M5
```

`text_norm` n'est pas une colonne du fichier des passages : le script la calcule à partir de `text_clean` (« ى » → « ي », « أ إ آ » → « ا »). Fichiers produits avec le suffixe `_text_norm`.

## 6. Courbe d'apprentissage (E5)

```bash
.venv/bin/python src/learning_curve.py
.venv/bin/python src/plot_learning_curve.py
```

Entraîne M1 et M2 sur 100, 250, 500, 1 000, 3 000, 10 000 passages par classe puis sur tout l'entraînement E1-B, avec la même validation et le même test. Les sous-ensembles sont imbriqués ; jusqu'à 1 000, le tirage est répété avec trois graines. Sorties : `results/metrics/E5_classic.json` et `results/figures/E5_courbe.png`.

## 7. Analyse de la formule de bénédiction chiite

```bash
.venv/bin/python src/analyse_formule.py --modele M1
```

Mesure la part des passages qui contiennent « عليه وآله » ou « وآله وسلم » dans chaque classe, les résultats du modèle avec et sans cette formule, et la part des erreurs qu'elle concerne (décision D13). Sortie : `results/metrics/E1B_M1_formule.json`.

## 8. Effet du genre (E3)

```bash
.venv/bin/python src/experience_genre.py --modele M1
```

Genres : pour le CA, étiquettes de genre d'OpenITI regroupées en grands genres (religion, histoire et biographies, lettres = littérature + langue, pensée et sciences) ; les œuvres qui en mélangent plusieurs sont mises de côté. Pour la MSA, annotation manuelle (`annotations/genres_msa.csv`).

Partitions : mêmes étapes et même graine que `split_dataset.py` (le script vérifie que chaque auteur est dans la même partition qu'en E1-B), mais CA et MSA sont équilibrés à l'intérieur de chaque genre.

1. score du modèle E1-B par genre et par classe ;
2. un modèle entraîné et testé sur un seul genre, comparé à un témoin entraîné sur tous les genres avec le même nombre de passages, et au modèle complet E1-B ;
3. tableau croisé : entraînement sur un genre, test sur chacun des autres.

Seuls les genres qui ont au moins 250 passages d'entraînement et 50 passages de test par classe sont gardés. Sortie : `results/metrics/E3_genre_M1.json`. Options : `--source E1B` (reprendre les passages de E1-B) et `--sans-lettres` (littérature et langue séparées) ; c'est la première version, gardée dans `results/metrics/E3_genre_M1_E1B_sans_lettres.json`.

## 9. Modèles CAMeLBERT (M3, M4)

Ces modèles demandent un GPU. Ils ont été entraînés sur le GPU d'un Mac (Apple, 16 Go, lots de 16) ; sans GPU, on peut utiliser Google Colab.

```bash
# sur son ordinateur : extraire les passages utiles (52 Mo), à déposer sur son Google Drive
.venv/bin/python src/export_bert.py
```

Sur son ordinateur : `.venv/bin/python src/train_bert.py --modele M3 --tache E1B --batch 16` (voir le tableau ci-dessous). Sur Colab : ouvrir `notebooks/camelbert_colab.ipynb` et lancer les cellules dans l'ordre. Le fichier `data/processed/donnees_bert.parquet` contient les passages E1-B et ceux de E3, avec leur genre ; il contient des textes OpenITI et ne doit pas être publié.

- **M3** : CAMeLBERT-MSA (`CAMeL-Lab/bert-base-arabic-camelbert-msa`), pré-entraîné sur de l'arabe moderne ;
- **M4** : CAMeLBERT-CA (`CAMeL-Lab/bert-base-arabic-camelbert-ca`), pré-entraîné sur de l'arabe classique.

Réglages : 256 sous-mots au plus par passage (le script affiche la part des passages coupés), taux d'apprentissage 2e-5, lots de 32 par défaut (16 sur un GPU de 16 Go, comme prévu par le cahier des charges ; sur le Mac, E3 et E5 ont été faits avec `--batch 8 --accumulation 2`, qui revient à des lots de 16 avec moins de mémoire) ; 3 époques (5 jusqu'à 3 000 passages par classe, 10 jusqu'à 1 000), en gardant l'époque qui a le meilleur F1 macro sur la validation.

| Commande (`src/train_bert.py`) | Ce qu'elle fait | Sorties |
|---|---|---|
| `--modele M3 --tache E1B` | entraînement complet E1-B ; test E1-B, puis test sur chaque genre de E3 | `results/metrics/E1B_M3.json`, `results/predictions/E1B_M3.csv` |
| `--modele M3 --tache E5` | courbe d'apprentissage, mêmes tailles et mêmes graines que pour M1 et M2 (validation réduite à 1 000 passages par classe) | `results/metrics/E5_bert_M3.json` |
| `--modele M3 --tache E3` | un modèle par genre, testé sur chaque genre | `results/metrics/E3_genre_M3.json` |

Même chose avec `--modele M4`. Pour E3 et E5, qui entraînent plusieurs modèles, l'option `--un-modele` entraîne un seul modèle puis s'arrête (code 10 s'il en reste) : on relance le script jusqu'au bout, ce qui vide la mémoire du GPU entre deux modèles ; les modèles déjà faits sont sautés.

Figure commune aux quatre modèles :

```bash
.venv/bin/python src/plot_learning_curve.py --entree results/metrics/E5_classic.json \
  results/metrics/E5_bert_M3.json results/metrics/E5_bert_M4.json --sortie results/figures/E5_courbe_bert.png
```

## 10. Test externe (E4) : KSUCCA et presse

**KSUCCA** (classique) se télécharge à la main sur https://sourceforge.net/projects/ksucca-corpus/files/ (le site refuse les téléchargements automatiques) : `Corpus.zip` (108 Mo, licence CC BY-NC 2.0) et `KSUCCA Metadata.xls`. On décompresse les textes dans `data/raw/ksucca/textes/` (dossiers `A` à `F`), on met le tableau dans `data/raw/ksucca/metadata.xls`, puis on le convertit une fois en CSV (il faut le paquet `xlrd`).

**Presse** (MSA) : échantillon de 5 000 articles du corpus Abu El-Khair, lu sur Hugging Face par `src/telecharger_presse.py` (D16). Le service limite le nombre de requêtes : le script attend et réessaie, compter environ 15 minutes.

```bash
.venv/bin/pip install xlrd
.venv/bin/python -c "import pandas as pd; pd.read_excel('data/raw/ksucca/metadata.xls').to_csv('data/raw/ksucca/metadata.csv', index=False)"
.venv/bin/python src/telecharger_presse.py
.venv/bin/python src/external_test.py
```

`src/external_test.py` prépare les passages comme ceux d'OpenITI (nettoyage de `src/build_passages.py`, 100 mots ; KSUCCA : au plus 30 par œuvre et 100 par auteur ; presse : un passage par article, au plus 500 par journal), retire ceux dont le texte est déjà dans l'entraînement E1-B (D15), entraîne M1 et M2 sur E1-B avec le C de `E1B.json`, mesure la part des passages bien classés dans chaque corpus, puis le F1 macro sur un ensemble équilibré des deux. Environ une minute et demie.

Sorties : `results/metrics/E4_ksucca_presse.json` (rappels, intervalles, détail par genre pour KSUCCA et par journal pour la presse, F1 macro de l'ensemble), `results/predictions/E4_ksucca_presse.csv`.

## 11. Variation selon la partition

```bash
.venv/bin/python src/graines_partition.py --graines 1 2 3 4
```

Refait les partitions E1-B et E1-A avec les graines 1 à 4 (`src/split_dataset.py --seed`), réentraîne M1 et M2 (`src/train_classic.py`) et résume les scores avec ceux de la graine 42. Les partitions et résultats de chaque graine vont dans `data/interim/graines/` (non suivi par Git). Environ 20 minutes.

Sortie : `results/metrics/E1_graines.json` (scores par graine, moyenne, écart-type, écart E1-A − E1-B).

## 12. Quasi-doublons entre entraînement et test

```bash
.venv/bin/python src/quasi_doublons.py --modeles M1 M2 M3 M4
```

Pour chaque passage de test E1-B, part de ses 8-grammes de mots déjà présents dans l'entraînement (même mesure que pour KSUCCA, D15) ; F1 macro recalculé sans les passages au-dessus de 20, 50 et 80 %, à partir des prédictions déjà enregistrées (`results/predictions/E1B_*.csv`). Environ 4 minutes.

Sortie : `results/metrics/E1B_quasi_doublons.json`.

## 13. À venir

E6 (analyse des erreurs et des traits), par les rôles B et C.

## Reproductibilité

- Version d'OpenITI fixée : 2025.1.9.
- Graine aléatoire : 42 partout (`--seed`).
- Relancer les étapes 1 à 4 dans l'ordre redonne les mêmes fichiers.
