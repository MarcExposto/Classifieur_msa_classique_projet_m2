# Classifieur arabe classique / arabe standard moderne

Projet de Master 2 TAL (cours « TAL pour les langues peu dotées »).
Équipe : Mehimda Anès, Exposto Marc, Yaya Sarah, Omar Zeinab.

## Le projet en bref

L'arabe s'écrit sous deux grandes formes :

- l'**arabe classique** (CA), la langue des textes anciens : Coran, poésie, histoire, droit, du VIIe au XIXe siècle ;
- l'**arabe standard moderne** (MSA), la langue écrite d'aujourd'hui : presse, livres, administration.

Les deux se ressemblent beaucoup : même alphabet, même grammaire de base, une grande partie du vocabulaire en commun. Nous construisons un programme qui lit un extrait de texte de 100 mots et dit s'il est en arabe classique ou en arabe moderne.

La difficulté n'est pas seulement d'obtenir un bon score. Un programme peut avoir un très bon score pour de mauvaises raisons : reconnaître l'auteur, le sujet (religion contre actualité) ou la façon dont le texte a été édité, au lieu de reconnaître la langue. Une bonne partie du projet consiste à repérer et empêcher ces raccourcis.

## Questions de recherche

Peut-on distinguer automatiquement l'arabe classique de la MSA, sans que le modèle apprenne le thème ou l'auteur à la place ?

- **Q1.** Un modèle simple (n-grammes de caractères + SVM) suffit-il ?
- **Q2.** Un modèle pré-entraîné (CAMeLBERT, version MSA et version classique) fait-il mieux, surtout avec peu de données ?
- **Q3.** Le classifieur repose-t-il sur la variété de langue, ou sur le thème, l'auteur et les conventions d'édition ?

Les termes techniques sont expliqués dans le [glossaire](docs/glossaire.md).

## Où en est le projet

| Étape | État |
|---|---|
| Audit du corpus OpenITI | fait |
| Sélection des œuvres et étiquetage CA / MSA | fait |
| Nettoyage des textes et découpage en passages de 100 mots | fait (200 255 passages) |
| Partitions entraînement / validation / test | fait |
| Modèles simples (M0, M1, M2) et expérience E1 (biais d'auteur) | fait : F1 macro 0,88 sur des auteurs jamais vus |
| Expérience E5 (courbe d'apprentissage) pour M1 et M2 | fait |
| Expérience E2 (avec et sans ponctuation, et avec orthographe normalisée) | fait : ni la ponctuation ni l'orthographe des éditeurs ne servent de raccourci |
| Modèle M5 (sous-mots WordPiece + régression logistique) | fait : 0,885, comme M1 |
| Annotation du genre des 1 806 œuvres MSA | fait (`annotations/genres_msa.csv`) |
| Expérience E3 (genre) pour M1 et M2 | fait : à genre égal, le score baisse nettement (0,72 à 0,79 sur les textes religieux) |
| Modèles CAMeLBERT (M3, M4) sur E1-B | fait : 0,92 (M3) et 0,93 (M4), environ 4 points de plus que M1 |
| CAMeLBERT : E3 (genre) et E5 (courbe d'apprentissage) | fait : avec 100 passages par classe, CAMeLBERT fait déjà aussi bien que M1 avec tout ; le biais de genre reste (0,87 sur la religion) |
| Variation selon la partition (5 graines, M1 et M2) | fait : le score E1-B varie de 0,86 à 0,89 selon le tirage (moyenne 0,875) ; biais d'auteur faible mais systématique (1 à 2 points) |
| Quasi-doublons entre entraînement et test | fait : 0,7 % des passages de test, sans effet sur les scores |
| Expérience E4 (test externe : KSUCCA, presse) | fait : hors d'OpenITI, M1 reconnaît 94 % des passages classiques et 99,5 % des passages de presse ; le modèle n'a pas seulement appris le style de l'éditeur Hindawi |
| Expérience E6 (analyse des erreurs et des traits) | à faire (rôles B et C) |

Résultats détaillés et points ouverts : [bilan d'étape](docs/bilan.md).

## Les données

Les textes viennent d'**OpenITI**, une grande bibliothèque numérique de textes arabes anciens et modernes (version 2025.1.9).

**Comment on sait si un texte est classique ou moderne ?** On regarde l'année de mort de son auteur, en calendrier de l'hégire. Elle figure au début de l'identifiant de chaque texte : `0310Tabari` = al-Ṭabarī, mort en 310 de l'hégire (vers 923).

- **CA** : auteur mort avant 1200 H (vers 1786) ;
- **MSA** : auteur mort après 1350 H (vers 1932) ;
- auteurs morts entre les deux : exclus, car c'est une période de transition où la frontière est floue.

Cette règle a des pièges (dates conventionnelles, textes anciens publiés sous le nom de leur éditeur moderne) : ils sont décrits dans le [journal des décisions](docs/decisions.md).

**Le dépôt ne contient pas les textes**, car leurs licences n'autorisent pas à les redistribuer. Il contient les scripts pour les télécharger et les préparer, et les listes d'identifiants des extraits utilisés.

| Source | Rôle | Lien |
|---|---|---|
| OpenITI 2025.1.9 | Entraînement et test (CA et MSA) | https://doi.org/10.5281/zenodo.7764025 |
| KSUCCA | Test externe, arabe classique (E4) | https://sourceforge.net/projects/ksucca-corpus |
| Abu El-Khair (échantillon de 5 000 articles) | Test externe, arabe moderne de presse (E4, à la place d'OSIAN, introuvable : D16) | https://arxiv.org/abs/1611.04033 |

## Comment fonctionne le système

1. **Audit** : on compte combien de textes, d'auteurs et de mots on a pour chaque classe.
2. **Sélection** : on garde les œuvres utilisables et on leur donne l'étiquette CA ou MSA.
3. **Préparation** : on nettoie les textes (balises techniques, numéros de page, notes d'éditeur, chiffres) et on les découpe en passages de 100 mots.
4. **Partitions** : on sépare les passages en trois groupes : entraînement (pour apprendre), validation (pour régler les modèles) et test (pour la note finale). Un même auteur n'apparaît jamais dans deux groupes.
5. **Modèles et évaluation** : on entraîne plusieurs modèles, on mesure leurs résultats sur le test, et on regarde quels mots ils utilisent pour décider, afin de repérer les raccourcis.

Le détail de chaque étape, avec les commandes, est dans [docs/pipeline.md](docs/pipeline.md).

## Organisation du dépôt

| Dossier ou fichier | Contenu |
|---|---|
| `src/` | les scripts Python, un par étape |
| `notebooks/` | le notebook Colab des modèles CAMeLBERT (si l'on n'a pas de GPU) |
| `docs/pipeline.md` | les étapes du système et les commandes pour les relancer |
| `docs/decisions.md` | les difficultés rencontrées et les choix faits, avec leurs raisons |
| `docs/glossaire.md` | les termes techniques expliqués simplement |
| `docs/bilan.md` | où en est le projet : résultats et points à décider |
| `docs/limites.md` | les limites et angles morts de chaque résultat |
| `manifests/` | les listes d'identifiants : œuvres retenues (`works.csv`) et passages de chaque partition (`E1A_*.csv`, `E1B_*.csv`) |
| `results/audit/` | les résultats de l'audit du corpus |
| `results/metrics/`, `results/figures/` | scores des modèles, mots discriminants et graphiques |
| `results/predictions/` | réponse des modèles pour chaque passage du test (sans le texte) |
| `configs/`, `tests/`, `annotations/` | réglages, tests automatiques et annotations manuelles (genre des œuvres MSA) |
| `data/` | les textes téléchargés et préparés ; **absent du dépôt**, chacun le recrée chez soi |
| `requirements.txt` | les bibliothèques Python nécessaires |
| `organisation.docx` | répartition du travail dans l'équipe |

## Lancer le projet

Il faut Python 3.9 ou plus récent et environ 15 Go d'espace disque.

```bash
# 1. Installer les bibliothèques
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt

# 2. Télécharger les données OpenITI (2,9 Go)
mkdir -p data/raw
curl -L -o data/raw/OpenITI_metadata_2025-1-9_pri.tsv \
  https://zenodo.org/api/records/18613982/files/OpenITI_metadata_2025-1-9_pri.tsv/content
curl -L -o data/raw/OpenITI-pri-data_v9.zip \
  https://zenodo.org/api/records/18613982/files/OpenITI-pri-data_v9.zip/content

# 3. Lancer les étapes dans l'ordre
.venv/bin/python src/audit_corpus.py --meta data/raw/OpenITI_metadata_2025-1-9_pri.tsv
.venv/bin/python src/select_works.py --meta data/raw/OpenITI_metadata_2025-1-9_pri.tsv
.venv/bin/python src/build_passages.py --zip data/raw/OpenITI-pri-data_v9.zip
.venv/bin/python src/split_dataset.py
.venv/bin/python src/train_classic.py --experience E1B
.venv/bin/python src/train_classic.py --experience E1A
.venv/bin/python src/train_classic.py --experience E1B --modeles M5
.venv/bin/python src/learning_curve.py
.venv/bin/python src/plot_learning_curve.py
.venv/bin/python src/experience_genre.py --modele M1
```

La préparation des passages prend une dizaine de minutes. Relancer ces commandes redonne exactement les mêmes fichiers.

## Références

- Alkhazi & Teahan (2017). *Classifying and Segmenting Classical and Modern Standard Arabic using Minimum Cross-Entropy.* IJACSA 8(4).
- Belinkov et al. (2019). *Studying the History of the Arabic Language: Language Technology and a Large-Scale Historical Corpus.* Language Resources and Evaluation.
- Inoue et al. (2021). *The Interplay of Variant, Size, and Task Type in Arabic Pre-trained Language Models.* WANLP.
- Alhathloul & Ahmad (2026). *Automatic Classification of Arabic Literature into Historical Eras.* arXiv:2601.16138.

## Licences

- **Code** : MIT (voir `LICENSE`).
- **Données** : non incluses, chaque source garde sa licence.
  - OpenITI : CC BY-NC-SA 4.0
  - KSUCCA : CC BY-NC 2.0
  - Abu El-Khair : licence non précisée (utilisé seulement pour l'évaluation, non redistribué)
- **Fichiers dérivés** (identifiants des passages, annotations) : CC BY-NC-SA 4.0, comme OpenITI.
