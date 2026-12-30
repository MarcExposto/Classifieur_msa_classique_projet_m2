# Bilan d'étape — partie D (code)

**Date :** 30 décembre 2026
**Branche :** `anes`

## En une phrase

Les modèles simples atteignent un F1 macro de 0,88 sur des auteurs jamais vus, avec un biais d'auteur faible (1 à 2 points) et sans dépendre de la ponctuation ; mais l'expérience E3 montre qu'une bonne partie de ce score vient du **genre** des textes : à genre égal, sur les textes religieux, le score tombe à 0,72–0,78. CAMeLBERT (M3, M4) fait mieux (0,92–0,93), surtout avec peu de données, mais le biais de genre demeure.

## 1. Ce qui est fait

| Étape | Résultat |
|---|---|
| Audit d'OpenITI | assez de textes MSA dans OpenITI : on peut se passer de la presse et de Wikipédia |
| Sélection des œuvres | 2 240 auteurs CA, 551 auteurs MSA, 7 400 œuvres |
| Nettoyage et découpage | 200 255 passages de 100 mots, dont 780 retirés ensuite (D14) |
| Partitions | entraînement 40 404 passages, validation 9 576, test 8 216 ; autant de CA que de MSA ; un auteur n'est jamais dans deux partitions |
| Modèles M0, M1, M2, M5 | entraînés et évalués |
| Modèles CAMeLBERT M3, M4 | entraînés et évalués : E1-B, E3, E5 |
| Expérience E1 (biais d'auteur) | faite |
| Expérience E2 (avec et sans ponctuation) | faite pour M1 et M2 ; variante avec orthographe normalisée (D11) pour M1, M2, M5 |
| Expérience E3 (genre) | faite pour M1 et M2 (genres MSA annotés à la main, genres CA tirés d'OpenITI) |
| Expérience E5 (courbe d'apprentissage) | faite pour M1 et M2 |
| Variation selon la partition | 5 graines pour E1-B et E1-A (M1, M2) |
| Expérience E4 (test externe) | faite pour M1 et M2 : KSUCCA (classique) et presse Abu El-Khair (MSA, à la place d'OSIAN, D16) |
| Annotation des genres MSA | 1 806 œuvres (`annotations/genres_msa.csv`) |
| Documentation | `README.md`, `docs/pipeline.md`, `docs/decisions.md`, `docs/glossaire.md` |

## 2. Ce que les données nous ont appris

Ces points sont détaillés dans `docs/decisions.md` (numéros entre parenthèses). Ils sont directement utilisables dans la partie 5 du rapport et dans les limites.

1. **OpenITI suffit pour les deux classes (D01).** Garder une seule source évite que le modèle reconnaisse la source au lieu de la langue. KSUCCA et un corpus de presse (Abu El-Khair, à la place d'OSIAN, D16) servent seulement de tests externes (E4).
2. **La date 1450 H est une date conventionnelle (D03).** OpenITI l'attribue aux auteurs vivants ou non datés, y compris des collectifs, des institutions et des sites web, qu'on a exclus.
3. **Des textes classiques sont rangés sous le nom de leur éditeur moderne (D04, D14).** 41 textes repérés par les métadonnées, puis 26 autres repérés en annotant les genres (abrégés d'al-Dhahabī ou d'Ibn Kathīr, recueils d'anecdotes anciennes…). Tous exclus. L'étiquetage par la date de l'auteur laisse donc du bruit, que seule une relecture humaine fait apparaître.
4. **Les textes d'OpenITI n'ont pas de voyelles (D07).** Le biais de vocalisation prévu dans la présentation ne se pose pas. L'expérience E2 porte donc sur la ponctuation.
5. **Les conventions d'édition trahissent la classe (D08, D12, D13).** La MSA contient deux fois plus de chiffres, quatre fois plus d'appels de note, des références comme « (ج 3 ص 45) » ; le classique contient plus de références coraniques ajoutées par les éditeurs. Tout cela est retiré des textes.
6. **Même dans une seule source, les genres ne sont pas répartis pareil (E3).** Le CA d'OpenITI est surtout religieux et savant ; la MSA vient à 80 % de l'éditeur Hindawi (romans, essais, histoire, traductions). Le modèle en profite : voir la section 4, E3.

## 3. Historique des résultats

Les résultats de chaque version sont conservés pour la comparaison :

| Version | Dossier | Ce qui a changé ensuite |
|---|---|---|
| v1 | `results/*/v1_avant_D12/` | restes de références bibliographiques retirés (D12, D13) |
| v2 | `results/*/v2_avant_D14/`, `manifests/v2_avant_D14/` | 26 textes anciens rangés en MSA exclus (D14) |
| v3 (actuelle) | `results/metrics/`, `results/predictions/` | — |

F1 macro de M1 sur le test E1-B : 0,886 (v1), 0,886 (v2), 0,884 (v3).

- **D12 et D13** n'ont presque pas changé le score, mais ont nettoyé la liste des mots discriminants : en v1, les mots les plus typiques de la MSA étaient « (مسألة », « ص », « (ج ص », des restes de références. Sans l'analyse des traits, ce score aurait été accepté tel quel.
- **D14** : à modèles égaux, en retirant seulement les passages des 26 textes de l'ancien test, M1 passe de 0,886 à 0,892 (rappel MSA : 85,1 % → 86,2 %) ; ces passages étaient de « fausses erreurs ». Après redécoupage des partitions, le score est de 0,884 : le changement des auteurs du test pèse autant que la correction.

## 4. Résultats actuels (v3)

F1 macro sur le test (de 0 à 1 ; le hasard donne 0,5). Entre crochets, l'intervalle de confiance à 95 % (bootstrap par auteur).

### E1 : biais d'auteur

| Modèle | E1-A : partition au hasard | E1-B : partition par auteur |
|---|---:|---:|
| M0 : au hasard | 0,506 | 0,508 |
| M1 : caractères + SVM | 0,890 [0,879 – 0,900] | **0,884** [0,859 – 0,907] |
| M2 : mots + régression logistique | 0,892 [0,882 – 0,903] | 0,880 [0,856 – 0,900] |
| M5 : sous-mots WordPiece + régression logistique | — | 0,885 [0,861 – 0,907] |
| M3 : CAMeLBERT-MSA | — | 0,921 [0,902 – 0,940] |
| M4 : CAMeLBERT-CA | — | **0,926** [0,908 – 0,943] |

- **Les modèles simples marchent bien** sur des auteurs qu'ils n'ont jamais vus (question Q1).
- **Biais d'auteur faible (hypothèse H3 faiblement confirmée).** Le score baisse de moins d'un point (M1) à un point (M2) quand les auteurs du test sont inconnus, et les intervalles se recouvrent ; avec cinq partitions, la baisse est systématique, de 1 à 2 points en moyenne (voir ci-dessous). Explication probable : avec plus de 2 000 auteurs et au plus 100 passages chacun, le modèle ne peut pas mémoriser les auteurs. C'est très différent d'Alhathloul & Ahmad (2026), qui perdaient 16 points sur des auteurs inédits.
- **Le classique est mieux reconnu que la MSA** : en E1-B, M1 retrouve 92 % des passages CA et 85 % des passages MSA. E3 explique pourquoi.
- **CAMeLBERT fait mieux que les modèles simples (question Q2)** : environ 4 points de plus que M1. L'intervalle de M4 ne recouvre plus celui de M1, celui de M3 à peine. Le gain vient surtout de la MSA : 465 passages MSA classés CA pour M3 et 361 pour M4, contre 626 pour M1 (rappel MSA : 89 % et 91 %, contre 85 %).
- **M3 et M4 sont à égalité** (0,005 d'écart). Attention : CAMeLBERT-CA a été pré-entraîné sur OpenITI et a pu voir nos textes de test (voir `docs/limites.md`).
- M3 et M4 donnent la même réponse que M1 pour 92 % et 91 % des passages, et la même réponse entre eux pour 94 %.

**Et avec d'autres partitions ?** Les partitions ont été refaites avec quatre autres graines (1 à 4), et M1 et M2 réentraînés à chaque fois (`src/graines_partition.py`) :

| Graine | E1-B M1 | E1-B M2 | E1-A M1 | E1-A M2 | M1 E1-B : rappel CA / MSA |
|---|---:|---:|---:|---:|---:|
| 42 (résultats principaux) | 0,884 | 0,880 | 0,890 | 0,892 | 92,2 % / 84,8 % |
| 1 | 0,885 | 0,884 | 0,886 | 0,889 | 92,9 % / 84,2 % |
| 2 | 0,875 | 0,870 | 0,882 | 0,887 | 93,1 % / 81,9 % |
| 3 | 0,867 | 0,864 | 0,884 | 0,887 | 92,4 % / 81,1 % |
| 4 | 0,862 | 0,861 | 0,891 | 0,895 | 93,6 % / 78,9 % |
| **Moyenne (écart-type)** | **0,875 (0,010)** | **0,872 (0,010)** | 0,887 (0,004) | 0,890 (0,004) | |

- **Le score E1-B dépend du tirage d'environ 2 points** (0,862 à 0,885 pour M1). La graine 42 tombe parmi les meilleures : le score réaliste de M1 sur des auteurs inconnus est plutôt **0,87–0,88**.
- **Cette variation vient de la MSA** : le rappel CA est stable (92 à 94 %), le rappel MSA varie de 79 à 85 % selon la quarantaine d'auteurs modernes qui tombent dans le test.
- **Le biais d'auteur est faible mais systématique** : E1-A est meilleur que E1-B avec les cinq graines, de 0,1 à 3 points (en moyenne 1,2 point pour M1, 1,8 pour M2). L'hypothèse H3 est donc confirmée, mais l'effet reste très loin des 16 points d'Alhathloul & Ahmad (2026).
- **M1 et M2 sont équivalents** : M1 est devant à chaque graine, mais de moins d'un point.
- **Le gain de CAMeLBERT (4 points avec la graine 42) dépasse la variation due au tirage** (2 points), mais CAMeLBERT n'a pas été réentraîné avec les autres graines.

Fichier : `results/metrics/E1_graines.json`.

**Quasi-doublons entre entraînement et test.** Seuls les doublons exacts sont retirés (D10). Pour chaque passage de test, on mesure la part de ses 8-grammes de mots déjà présents dans l'entraînement (`src/quasi_doublons.py`) : 54 passages sur 8 216 (0,7 % ; 41 CA, 13 MSA) dépassent 20 %, 7 dépassent 50 %. Sans eux, les scores ne bougent pas (M1 : 0,884 → 0,885 ; M2, M3, M4 : inchangés à 0,001 près), et M1 ne les classe pas mieux que les autres (85 % contre 88 %). Les quasi-doublons ne faussent pas les résultats. Fichier : `results/metrics/E1B_quasi_doublons.json`.

Fichiers : `results/metrics/E1B_M3.json`, `results/metrics/E1B_M4.json`, `results/predictions/E1B_M3.csv`, `results/predictions/E1B_M4.csv`. Entraînement : 3 époques, lots de 16, sur le GPU d'un Mac (environ 2 h 45 de calcul par modèle).

### E3 : le genre

**Genres.** Pour le CA, ils sont tirés des étiquettes de genre d'OpenITI (58 % des œuvres en ont une ; les œuvres qui mélangent deux genres sont mises de côté). Pour la MSA, ils viennent de l'annotation manuelle. La littérature et la langue sont regroupées en « lettres » : la littérature classique étiquetée est trop rare pour être étudiée seule (62 auteurs), et beaucoup d'œuvres classiques portent les deux étiquettes. Script : `src/experience_genre.py`.

**Partitions.** Mêmes règles qu'en E1-B (un auteur reste dans la même partition), mais CA et MSA sont équilibrés à l'intérieur de chaque genre au lieu de réduire le classique globalement : on dispose ainsi de 3 à 25 fois plus de passages classiques par genre que dans le test E1-B.

**1. Score par genre** (F1 macro, CA et MSA en nombre égal dans chaque genre) :

| Genre | Test : passages par classe (auteurs CA / MSA) | Modèle complet (tous genres, ~20 000 passages par classe) | Modèle entraîné sur ce genre seulement | Témoin : tous genres, même taille |
|---|---:|---:|---:|---:|
| Religion | 610 (103 / 18) | **0,72** [0,63 – 0,79] | **0,78** [0,71 – 0,84] (4 410) | 0,70 |
| Histoire et biographies | 801 (33 / 28) | 0,81 [0,74 – 0,86] | 0,85 [0,79 – 0,89] (3 404) | 0,78 |
| Lettres | 1 376 (41 / 36) | 0,95 [0,92 – 0,97] | 0,96 [0,92 – 0,98] (5 302) | 0,93 |
| Pensée et sciences | 145 (**5** / 16) | 0,97 | 0,99 (449) | 0,85 |

Sur le test E1-B, le modèle complet reconnaît 92 % des passages CA religieux, mais seulement **53 %** des passages MSA religieux (contre 95 % pour les lettres modernes).

**Et CAMeLBERT ?** Modèles complets de E1-B, testés sur les mêmes tests par genre (F1 macro), et rappel MSA par genre sur le test E1-B :

| Genre | M1 | M3 | M4 | Rappel MSA (test E1-B) : M1 / M3 / M4 |
|---|---:|---:|---:|---:|
| Religion | 0,72 [0,63 – 0,79] | 0,83 [0,76 – 0,89] | 0,85 [0,78 – 0,91] | 53 % / 71 % / 75 % |
| Histoire et biographies | 0,81 [0,74 – 0,86] | 0,89 [0,84 – 0,93] | 0,88 [0,84 – 0,92] | 80 % / 85 % / 89 % |
| Lettres | 0,95 [0,92 – 0,97] | 0,97 [0,94 – 0,98] | 0,97 [0,94 – 0,99] | 95 % / 95 % / 96 % |
| Pensée et sciences | 0,97 | 0,98 | 0,98 | 95 % / 97 % / 98 % |

CAMeLBERT réduit le biais de genre sans le supprimer : la religion reste 12 à 14 points sous les lettres, et le modèle y laisse encore passer un texte moderne sur quatre.

**CAMeLBERT entraîné sur un seul genre** (F1 macro sur le test du même genre ; entre parenthèses, le modèle complet) :

| Genre | M1 | M3 | M4 |
|---|---:|---:|---:|
| Religion | 0,78 (0,72) | 0,87 [0,82 – 0,91] (0,83) | 0,87 [0,82 – 0,92] (0,85) |
| Histoire et biographies | 0,85 (0,81) | 0,89 (0,89) | 0,91 (0,88) |
| Lettres | 0,96 (0,95) | 0,96 (0,97) | 0,96 (0,97) |

- **Même constat que pour M1** : sur la religion, un modèle entraîné sur ce seul genre, avec quatre fois moins de passages, fait mieux que le modèle complet (0,87 contre 0,83–0,85). Le déséquilibre des genres pèse donc aussi sur CAMeLBERT.
- **Le transfert d'un genre à l'autre reste mauvais** : entraîné sur les lettres, CAMeLBERT obtient 0,69 (M3) et 0,66 (M4) sur la religion, comme M1 (0,65).
- Pensée et sciences : 0,98–0,99, mais avec 5 auteurs CA dans le test (non fiable).

Fichiers : `results/metrics/E3_genre_M3.json`, `results/metrics/E3_genre_M4.json`.

**2. Entraîné sur un genre, testé sur un autre** (lignes : genre d'entraînement ; colonnes : genre de test) :

| | Religion | Histoire | Pensée | Lettres |
|---|---:|---:|---:|---:|
| Religion | **0,78** | 0,69 | 0,65 | 0,80 |
| Histoire | 0,73 | **0,85** | 0,57 | 0,88 |
| Pensée | 0,48 | 0,43 | **0,99** | 0,56 |
| Lettres | 0,65 | 0,78 | 0,84 | **0,96** |

Ce qu'il faut en retenir :

- **Le biais de genre est réel (question Q3).** Sur les textes religieux, le modèle complet ne reconnaît qu'un texte moderne sur deux : il associe « religieux » à « classique ». Le score global de 0,88 profite du fait que la MSA d'OpenITI est surtout faite de lettres et d'essais, et le CA surtout de religion.
- **Plus de données ne compense pas le déséquilibre des genres.** Sur la religion, un modèle entraîné sur 4 fois moins de passages, mais du bon genre, fait mieux que le modèle complet (0,78 contre 0,72).
- **À genre égal, la tâche est plus difficile** que ne le dit le score global : 0,72 à 0,78 pour la religion, 0,81 à 0,85 pour l'histoire. Elle reste facile pour les lettres (0,95).
- **Ce qui est appris sur un genre se transfère mal** : entraîné sur les lettres, le modèle obtient 0,65 sur la religion.
- **Limites** : seulement 18 auteurs MSA dans le test de religion et 5 auteurs CA dans le test de pensée et sciences (résultat non fiable, à ne pas commenter) ; les genres MSA viennent d'une annotation rapide, à relire ; les genres CA dépendent des étiquettes d'OpenITI.

**Et M2 ?** Même expérience avec M2 (mots + régression logistique) :

| Genre | Modèle complet | Entraîné sur ce genre seulement | Témoin : tous genres, même taille | Rappel MSA (test E1-B) |
|---|---:|---:|---:|---:|
| Religion | 0,74 [0,65 – 0,81] | 0,79 [0,72 – 0,83] | 0,70 | 57 % |
| Histoire et biographies | 0,82 [0,76 – 0,86] | 0,82 [0,76 – 0,87] | 0,76 | 83 % |
| Lettres | 0,93 [0,90 – 0,95] | 0,95 [0,92 – 0,97] | 0,92 | 95 % |
| Pensée et sciences | 0,96 | 0,99 | 0,73 | 95 % |

- **Même biais que M1** : sur la religion, M2 ne reconnaît que 57 % des passages modernes (M1 : 53 %), et un modèle entraîné sur la seule religion fait mieux que le modèle complet (0,79 contre 0,74).
- **Même mauvais transfert** : entraîné sur les lettres, M2 obtient 0,65 sur la religion (M1 : 0,65).
- Seule différence : pour l'histoire, le modèle entraîné sur ce seul genre ne fait pas mieux que le modèle complet (0,82 contre 0,82 ; M1 : 0,85 contre 0,81).

Fichiers : `results/metrics/E3_genre_M1.json`, `results/metrics/E3_genre_M2.json` ; première version (partitions E1-B, littérature et langue séparées) : `results/metrics/E3_genre_M1_E1B_sans_lettres.json`.

### E2 : le modèle dépend-il de la ponctuation ?

La ponctuation d'OpenITI est en grande partie ajoutée par les éditeurs modernes, y compris dans les textes classiques. On a réentraîné les modèles sur les mêmes passages sans aucune ponctuation (E1-B).

| Modèle | Avec ponctuation | Sans ponctuation | Écart |
|---|---:|---:|---:|
| M1 : caractères + SVM | 0,884 [0,859 – 0,907] | 0,880 [0,855 – 0,902] | −0,004 |
| M2 : mots + régression logistique | 0,880 [0,856 – 0,900] | 0,881 [0,858 – 0,902] | +0,001 |
| M5 : sous-mots + régression logistique | 0,885 [0,861 – 0,907] | 0,877 [0,853 – 0,899] | −0,008 |

- **La ponctuation n'apporte presque rien**, alors qu'elle diffère entre les classes (un passage MSA de 100 mots a en moyenne 6,2 virgules et 2,8 points, contre 4,7 et 1,6 en CA ; les « ? » et « ! » sont trois fois plus fréquents en MSA ; les deux-points deux fois plus fréquents en CA, après « قال »).
- **Conséquence** : garder la version avec ponctuation comme version principale est sans risque.

Fichiers : `results/metrics/E1B_text_nopunct.json`, `results/metrics/E1B_text_nopunct_M2_traits.csv`.

**Et l'orthographe ?** Variante prévue par D11 : orthographe normalisée (« ى » final → « ي », alifs avec hamza « أ إ آ » → « ا »), calculée à partir du texte nettoyé (`--texte text_norm`).

| Modèle | Texte d'origine | Orthographe normalisée | Écart |
|---|---:|---:|---:|
| M1 | 0,884 [0,859 – 0,907] | 0,889 [0,865 – 0,910] | +0,005 |
| M2 | 0,880 [0,856 – 0,900] | 0,883 [0,860 – 0,903] | +0,003 |
| M5 | 0,885 [0,861 – 0,907] | 0,888 [0,864 – 0,909] | +0,003 |

- **L'orthographe des éditeurs n'est pas un raccourci** : sans elle, les scores ne baissent pas (ils montent même un peu, bien moins que la variation due à la partition).
- **La graphie « فى » est plus fréquente en CA qu'en MSA** dans l'entraînement (5,3 % des « في / فى » en CA, 1,3 % en MSA ; « شىء » : 9,5 % contre 1,2 %) : l'inquiétude de D11, qui portait sur les livres de Hindawi, ne se vérifie pas sur l'ensemble de la classe MSA.
- **Les mots typiques restent les mêmes** (formules de transmission, connecteurs modernes). La normalisation confond aussi « على » (*ʿalā*, « sur ») et « علي » (le nom *ʿAlī*), comme dans tout traitement de ce type.
- **Un reste d'annotation d'éditeur repéré** : « تام » (« complet ») est un trait CA de M2. Il vient d'étiquettes de mètre poétique (« البحر بسيط تام ») que le nettoyage (D08) ne retire que suivies de deux-points. 129 passages CA d'entraînement (0,6 %) et 14 de test en contiennent, et M1 les classe comme les autres (93 % contre 92 %) : effet négligeable, mais à corriger si les passages sont reconstruits.

Fichiers : `results/metrics/E1B_text_norm.json`, `results/metrics/E1B_text_norm_M2_traits.csv`, `results/metrics/E1B_text_norm_M5_traits.csv`.

### E5 : combien de données faut-il ?

F1 macro sur le test E1-B, selon le nombre de passages d'entraînement par classe (moyenne sur trois tirages jusqu'à 1 000).

| Passages par classe | 100 | 250 | 500 | 1 000 | 3 000 | 10 000 | 20 202 (tout) |
|---|---:|---:|---:|---:|---:|---:|---:|
| M1 | 0,806 | 0,833 | 0,843 | 0,851 | 0,863 | 0,873 | 0,884 |
| M2 | 0,775 | 0,807 | 0,817 | 0,836 | 0,853 | 0,872 | 0,880 |
| M3 : CAMeLBERT-MSA | 0,882 | 0,886 | 0,890 | 0,891 | 0,904 | 0,914 | 0,921 |
| M4 : CAMeLBERT-CA | 0,908 | 0,911 | 0,912 | 0,916 | 0,917 | 0,929 | 0,926 |

![Courbe d'apprentissage](../results/figures/E5_courbe.png)

- **Avec seulement 100 passages par classe, M1 atteint déjà 0,81** : la différence entre les deux variétés (et entre les genres, voir E3) est en grande partie visible au niveau des caractères.
- **Le score monte vite jusqu'à 1 000 passages, puis progresse lentement** : passer de 10 000 à 20 000 passages n'apporte qu'un point.
- **M1 est meilleur que M2 avec peu de données** (3 points à 100 passages) ; l'écart disparaît au-delà de 10 000.
- **CAMeLBERT fait beaucoup mieux avec peu de données (hypothèse H2 confirmée)** : avec 100 passages par classe, M3 obtient 0,88 et M4 0,91, autant ou plus que M1 avec tous les passages (0,884). L'écart avec M1 est de 8 à 10 points à 100 passages, et de 4 points avec tout.
- **Il gagne ensuite peu** : de 100 à 20 000 passages, 4 points pour M3 et 2 points pour M4. Le pré-entraînement apporte l'essentiel.
- **M4 est meilleur que M3 avec peu de données** (2 à 3 points jusqu'à 1 000 passages), puis l'écart se réduit. Il faut garder en tête que M4 a été pré-entraîné sur OpenITI (voir `docs/limites.md`).

![Courbe d'apprentissage, quatre modèles](../results/figures/E5_courbe_bert.png)

Fichiers : `results/metrics/E5_bert_M3.json`, `results/metrics/E5_bert_M4.json`.

Fichier : `results/metrics/E5_classic.json` (la version précédente est dans `v2_avant_D14/`).

### E4 : test externe (KSUCCA pour le classique, presse Abu El-Khair pour la MSA)

Passages préparés comme ceux d'OpenITI. Pour KSUCCA, on retire les passages dont le texte est déjà dans l'entraînement (D15). Pour la MSA, OSIAN étant introuvable, on prend un échantillon de 5 000 articles de presse de 10 journaux de 8 pays (D16). M1 et M2 sont entraînés sur E1-B. Chaque corpus ne contient qu'une classe : on mesure d'abord la part des passages bien classés, puis le F1 macro sur l'ensemble des deux, avec autant de passages de chaque classe.

| Modèle | KSUCCA : classés CA | Presse : classés MSA | F1 macro, ensemble | Test E1-B : rappel CA / MSA, F1 macro |
|---|---:|---:|---:|---:|
| M1 | 93,7 % [92,3 – 94,7] | 99,5 % [99,2 – 100] | 0,964 [0,935 – 0,973] | 92,2 % / 84,8 %, 0,884 |
| M2 | 92,4 % [91,1 – 93,5] | 99,7 % [99,5 – 99,9] | 0,958 [0,924 – 0,969] | 90,2 % / 85,8 %, 0,880 |

KSUCCA : 10 135 passages, 245 auteurs, 410 œuvres (344 passages retirés car déjà vus). Presse : 3 216 passages (les articles de moins de 110 mots ne donnent aucun passage), 10 journaux. Ensemble équilibré : 3 216 passages par classe.

| Genre KSUCCA (M1) | Passages | Auteurs | Classés CA |
|---|---:|---:|---:|
| Ḥadīth | 1 172 | 34 | 97,9 % |
| Exégèse du Coran | 349 | 13 | 97,7 % |
| Droit (fiqh) | 613 | 16 | 97,1 % |
| Littérature et éloquence | 1 411 | 40 | 92,7 % |
| Histoire | 520 | 17 | 90,6 % |
| Études coraniques | 724 | 25 | 89,0 % |
| Proverbes | 187 | 7 | 84,0 % |
| Géographie et voyages | 386 | 14 | 80,8 % |

- **Le modèle n'a pas seulement appris la MSA de Hindawi** : la presse de 8 pays est reconnue à 99,5 %, bien mieux que la MSA de notre test (84,8 %). Chaque journal dépasse 98,6 %, qu'il emploie la graphie égyptienne « فى » (Youm7 : 100 % des cas, Almasryalyoum : 61 %) ou non (les 8 autres : 4 % au plus) : cette graphie (D11) n'est pas le raccourci.
- **La presse est pourtant le cas facile** : c'est un genre profane, très loin du classique. La MSA difficile reste la MSA religieuse (53 % pour M1 dans le test E1-B, E3). Le F1 macro de 0,96 sur l'ensemble ne veut donc pas dire que le modèle est meilleur hors d'OpenITI : les deux corpus extérieurs sont plus faciles que notre test.
- **Les 15 passages de presse classés CA (M1) sont presque tous particuliers** : 6 citations anciennes (ḥadīth, fatwa sur la possession des chiens, anecdotes d'Ibn ʿAqīl et d'Ibn ʿAbd al-Ḥakam, chronique), qui sont de bonnes réponses au sens de la langue ; 6 poèmes nabaṭī (poésie en dialecte du Golfe, dans *al-Riyāḍ*), qui ne sont ni du CA ni de la MSA, que le modèle classe CA, peut-être parce qu'ils sont en vers ; 3 vraies erreurs seulement (articles de santé de *Youm7*).
- **Le classique est aussi bien reconnu hors d'OpenITI** (93,7 % contre 92,2 %) : le modèle ne s'appuie pas sur la préparation des textes d'OpenITI. Mais KSUCCA n'est pas un test indépendant : il vient surtout de shamela.ws, comme OpenITI, et environ 60 % de ses livres sont d'auteurs vus à l'entraînement (D15).
- **Le biais de genre se retrouve du côté classique** : les genres religieux sont presque toujours reconnus (ḥadīth, exégèse, droit : 97 à 98 %), les genres profanes moins bien (géographie et voyages : 81 %, proverbes : 84 %). En MSA (E3), c'était l'inverse : le religieux était mal reconnu. Le modèle associe le religieux au classique et le profane au moderne.

Fichiers : `results/metrics/E4_ksucca_presse.json`, `results/predictions/E4_ksucca_presse.csv` (identifiants et prédictions, sans texte).

### Mots les plus discriminants (M2, E1-B)

- **CA** : « ثنا », « نا », « حدثنا » (formules de transmission des ḥadīth), « قال », « قوله », « ويقال », « واعلم ».
- **MSA** : « عندما », « بينما », « ولكن », « ولكنه », « أمام », « قائلا », « الحياة », « القرن », « الحكومة », « عهد ».

Ce sont pour l'essentiel de vrais traits de la langue : connecteurs et tournures modernes d'un côté, formules de transmission et de commentaire de l'autre. D'autres relèvent du genre ou du contenu, ce que confirme E3 : « مصر », « سنة », « تاريخ » (histoire moderne), « وآله وسلم » et « والأحوط » (textes religieux chiites modernes), « اللي » (dialogues de romans), « و و » (listes de lettres dans quelques dictionnaires). À discuter dans l'analyse des traits (E6).

Fichier complet : `results/metrics/E1B_M2_traits.csv` (30 traits par classe).

### Sous-mots (M5)

M5 reprend M2, mais découpe le texte avec le vocabulaire WordPiece de CAMeLBERT : les clitiques collés au mot deviennent des unités à part (« وبالكتاب » → « وبال » + « ##كتاب »). Script : `src/train_classic.py --modeles M5`.

- **Même score que M1 et M2** (0,885 contre 0,884 et 0,880) : découper en sous-mots n'apporte pas d'information nouvelle par rapport aux n-grammes de caractères. M5 donne la même réponse que M1 pour 94 % des passages.
- **M5 s'appuie davantage sur la ponctuation** : ce découpage sépare les signes des mots, et « ، », « . », « ! », « ؟ » sont ses six premiers traits MSA. Sans ponctuation, il perd 0,8 point (contre 0,4 pour M1), un écart qui reste dans l'intervalle de confiance.
- **Nouveaux indices d'orthographe et de style** : « ##ىء » (graphie ancienne de « شيء ») et « فى » du côté CA ; « المصنف » (CA) contre « المؤلف » (MSA) pour « l'auteur ».
- **« أبو عيسى » est un trait MSA** : ce nom d'al-Tirmidhī vient surtout de deux spécialistes modernes du ḥadīth, al-Albānī (mort en 1420 H) et al-Mubārakfūrī (mort en 1353 H), qui écrivent dans le style classique et sont étiquetés MSA d'après leur date. Exemple des limites de l'étiquetage par la date (voir `docs/limites.md`).

Fichiers : `results/metrics/E1B.json`, `results/metrics/E1B_M5_traits.csv`, `results/predictions/E1B_M5.csv`, et les mêmes avec `_text_nopunct`.

### La formule de bénédiction chiite

« صلى الله عليه وآله وسلم » est en tête des traits MSA de M2. Mesure (`src/analyse_formule.py`) :

| | CA | MSA |
|---|---:|---:|
| Passages d'entraînement contenant la formule | 3,1 % | 3,4 % |
| M1 : passages bien classés, avec la formule | 75 % | 28 % |
| M1 : passages bien classés, sans la formule | 93 % | 86 % |

- **La formule est aussi fréquente dans les deux classes** : elle ne peut pas servir de raccourci à elle seule.
- **Les passages qui la contiennent sont difficiles**, surtout en MSA (54 passages de test, 28 % bien classés) : ce sont des textes religieux modernes, que le modèle prend pour du classique, comme le montre E3.
- **Ils expliquent peu d'erreurs** : 81 sur 948 pour M1.

## 5. Ce dont on a besoin de l'équipe

| Qui | Quoi | Pourquoi |
|---|---|---|
| Toute l'équipe | Relire et valider les décisions D01 à D14 (`docs/decisions.md`) | Elles engagent le rapport |
| Marc | Relire la branche `anes` et décider quand la fusionner dans `main` | Le README a été réécrit |
| B ou C | Relire un échantillon de 100 lignes de l'annotation des genres MSA (`annotations/genres_msa.csv`) | Fiabilité de E3 |
| B | Interpréter les mots les plus typiques de chaque classe (`results/metrics/E1B_M2_traits.csv`) à la lumière de E3 | Partie E6 du rapport |
| C | Trouver l'arabophone pour relire 100 passages | Mesurer les erreurs d'étiquetage restantes (D14 montre qu'il y en a) |
| C | Classer 50 erreurs de M1 (`results/predictions/E1B_M1.csv`) | Partie E6 du rapport |

## 6. Prochaines étapes (partie D)

1. Intégrer CAMeLBERT dans la partie 5 du rapport (fait dans le brouillon de la partie 5).
2. Pour le rapport : présenter en score principal le score global **et** le score à genre égal (religion, histoire) (fait dans le brouillon de la partie 5).
3. Test externe (E4) : fait (KSUCCA et presse Abu El-Khair).
