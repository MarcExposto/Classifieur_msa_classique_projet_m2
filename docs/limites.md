# Limites et angles morts des résultats

Ce document recense, pour chaque résultat du projet, ce qui peut le fausser ou en limiter la portée : la limite, ce qui la montre, ce qu'elle change dans l'interprétation, et ce qu'on peut faire. Il sert de base à la partie « limites » du rapport.

Les chiffres viennent de la version actuelle des résultats (v3, voir `docs/bilan.md`) ; les numéros D01, D02… renvoient à `docs/decisions.md`.

## 1. Limites communes à tous les résultats

### 1.1 L'étiquette dépend de la date de mort de l'auteur

- **Limite :** l'étiquette CA ou MSA n'est pas attribuée en lisant le texte, mais d'après la date de mort de l'auteur. Un texte ancien publié sous le nom d'un éditeur moderne est donc étiqueté MSA ; un auteur moderne qui écrit dans un style classique aussi.
- **Preuve :** 41 textes de ce type repérés par les métadonnées (D04), puis 26 autres en annotant les genres (D14). Ces derniers n'étaient visibles qu'à la lecture. Autre cas : des spécialistes modernes du ḥadīth qui écrivent dans le style classique, comme al-Albānī (mort en 1420 H) ou al-Mubārakfūrī (mort en 1353 H, juste après la limite), sont étiquetés MSA ; le nom « أبو عيسى » (al-Tirmidhī), qu'ils citent souvent, devient un trait MSA du modèle M5.
- **Conséquence :** il reste très probablement du bruit dans les étiquettes MSA, qu'on ne sait pas mesurer. Une partie des « erreurs » du modèle sont peut-être de bonnes réponses (c'était le cas pour 61 passages avant D14).
- **Que faire :** faire relire 100 passages tirés au hasard par un arabophone pour estimer le taux d'erreur d'étiquetage.

### 1.2 Une tâche plus facile que la réalité

- **Limite :** la période de transition (1200 à 1350 H, 761 versions) est exclue (D05). Il reste environ 150 ans (de l’hégire) entre le texte CA le plus récent et le texte MSA le plus ancien.
- **Conséquence :** les scores valent pour des textes nettement séparés dans le temps. Ils ne disent rien des textes du XIXe siècle (Nahḍa), qui sont justement les plus difficiles à classer. Il ne faut pas présenter le modèle comme capable de dater un texte.

### 1.3 Une seule source, dominée par un éditeur

- **Limite :** tout vient d'OpenITI (D01), et 80 % des œuvres MSA viennent de la fondation Hindawi (livres égyptiens : romans, essais, histoire, traductions).
- **Conséquence :** le modèle peut avoir appris « la MSA de Hindawi » plutôt que la MSA : graphies propres à ces éditions (« وفى », D11), choix de ponctuation, genres de ce catalogue. Les traductions modernes, gardées en MSA (D06), ont aussi leur propre style.
- **Fait :** test externe (E4, section 2.8). La presse de 8 pays (corpus Abu El-Khair, D16) est reconnue comme MSA à 99,5 % par M1 : le modèle n'a pas seulement appris la MSA de Hindawi. Mais la presse est le cas facile (genre profane) : on ne sait toujours pas comment le modèle se comporte sur de la MSA religieuse ou savante venue d'ailleurs que d'OpenITI.

### 1.4 Le genre n'est pas réparti de la même façon dans les deux classes

- **Limite :** le CA d'OpenITI est surtout religieux et savant ; la MSA surtout faite de lettres, d'essais et d'histoire.
- **Preuve :** expérience E3 (section 2.3).
- **Conséquence :** une partie du score global vient du genre et non de la langue. Il faut toujours présenter le score à genre égal à côté du score global.

### 1.5 Le score dépend de la partition

- **Limite :** les résultats principaux reposent sur une seule partition (graine 42). Les intervalles de confiance (bootstrap par auteur) tiennent compte de la variété des auteurs du test, mais pas du hasard du découpage lui-même.
- **Mesure :** avec cinq graines (`results/metrics/E1_graines.json`), M1 obtient de 0,862 à 0,885 en E1-B (moyenne 0,875, écart-type 0,010). La graine 42 (0,884) est parmi les meilleures. La variation vient du rappel MSA (79 à 85 %), qui dépend des auteurs modernes du test.
- **Conséquence :** le score réaliste de M1 sur des auteurs inconnus est plutôt 0,87–0,88 ; des écarts de moins de 2 points entre deux résultats obtenus avec une seule partition ne sont pas interprétables. E3, E4, E5 et CAMeLBERT n'ont été faits qu'avec la graine 42.

### 1.6 Format des données

- **Passages de 100 mots :** ils coupent les phrases (D09). Les résultats valent pour des extraits de cette longueur, pas pour une phrase isolée ni pour un texte entier.
- **Pas de voyelles :** OpenITI est déjà dévocalisé (D07). Le biais de vocalisation prévu au départ ne peut pas être étudié.
- **Doublons :** seuls les doublons exacts sont retirés (D10). Un même ḥadīth avec de légères variantes peut se trouver chez plusieurs auteurs, donc dans l'entraînement et dans le test. Mesure (`results/metrics/E1B_quasi_doublons.json`) : 54 passages de test sur 8 216 (0,7 %) ont plus de 20 % de leurs 8-grammes de mots déjà dans l'entraînement, 7 plus de 50 %. Sans eux, les scores ne changent pas (M1 : 0,884 → 0,885 ; M3, M4 : inchangés), et ils ne sont pas mieux classés que les autres. Les quasi-doublons ne faussent donc pas les résultats. Limite de la mesure : elle ne repère que les reprises presque mot pour mot, pas les paraphrases.
- **Nettoyage :** il retire les ajouts éditoriaux connus (D08, D12, D13), mais rien ne garantit qu'il n'en reste pas d'autres. Les 5 % du début et de la fin de chaque œuvre sont retirés, mais une introduction moderne plus longue reste dans un texte CA.
- **Déséquilibre des auteurs :** 2 240 auteurs CA contre 551 auteurs MSA. Le test compte 328 auteurs CA mais seulement 82 auteurs MSA : le score MSA repose sur beaucoup moins d'auteurs.

### 1.7 Réglages des modèles

- Seul le paramètre C a été réglé (3 valeurs). Les autres réglages (longueur des n-grammes, nombre de traits) sont fixés a priori. Les scores de M1 et M2 sont donc des scores « raisonnables », pas les meilleurs possibles ; cela compte pour la comparaison avec CAMeLBERT.

## 2. Limites propres à chaque résultat

### 2.1 E1 : biais d'auteur (0,884 en E1-B, 0,890 en E1-A pour M1)

| Limite | Conséquence |
|---|---|
| Plafond de 100 passages par auteur et plus de 2 000 auteurs : le modèle ne peut presque pas mémoriser les auteurs. | Le faible écart entre E1-A et E1-B montre que **notre protocole** neutralise le biais d'auteur, pas que ce biais n'existe pas. La comparaison avec Alhathloul & Ahmad (2026), qui perdent 16 points, doit le dire. |
| Les intervalles de confiance se recouvrent (E1-A [0,879 – 0,900], E1-B [0,859 – 0,907]). | Avec une seule partition, on ne pouvait pas conclure. Avec cinq graines, E1-A est toujours devant, de 0,1 à 3 points (1,2 en moyenne pour M1) : le biais d'auteur existe, mais il est petit. |
| En E1-A, les œuvres sont aussi partagées entre partitions. | L'écart mesure à la fois le biais d'auteur et le biais d'œuvre ; on ne peut pas les séparer. |
| L'erreur est déséquilibrée : 626 passages MSA classés CA, contre 322 CA classés MSA (M1). Rappel : 92 % en CA, 85 % en MSA. | Le F1 macro cache que le modèle se trompe deux fois plus sur la MSA. E3 explique une partie de cet écart (MSA religieuse). |
| Le score de validation (0,869) est inférieur au score de test (0,884). | Ce n'est pas une erreur, mais cela montre que le score dépend des auteurs tirés (voir 1.5). |

### 2.2 E2 : ponctuation (0,884 → 0,880 pour M1 ; 0,880 → 0,881 pour M2)

| Limite | Conséquence |
|---|---|
| On retire la ponctuation, mais pas les autres conventions d'édition (graphies de Hindawi, D11). | E2 montre que le modèle ne dépend pas de la ponctuation, pas qu'il ne dépend d'aucune convention d'édition. |
| Les écarts sont bien plus petits que la largeur des intervalles. | Conclusion correcte : « pas d'effet mesurable », et non « aucun effet ». |
| La variante avec orthographe normalisée (ى → ي, alifs, D11) ne fait pas baisser les scores (M1 : 0,884 → 0,889). | L'orthographe n'est pas un raccourci, mais seules ces deux conventions ont été testées (pas la hamza sur le waw ou le yāʾ, ni le tāʾ marbūṭa). |
| Des étiquettes de mètre poétique sans deux-points (« البحر بسيط تام ») ont échappé au nettoyage (D08) : 129 passages CA d'entraînement (0,6 %), 14 de test ; « تام » est un trait CA de M2. | Effet négligeable sur le score (M1 classe ces passages comme les autres), mais c'est un indice d'édition resté dans les données. À corriger si les passages sont reconstruits. |
| M5 (sous-mots) dépend un peu plus de la ponctuation (−0,8 point sans elle), car son découpage sépare les signes des mots. | La conclusion « la ponctuation n'apporte presque rien » dépend de la façon de découper le texte. |

### 2.3 E3 : genre (religion 0,72 à 0,78 ; histoire 0,81 à 0,85 ; lettres 0,95 ; pensée 0,97)

| Limite | Conséquence |
|---|---|
| Genres MSA : annotation manuelle rapide, faite à partir du titre et de recherches sur chaque livre, et pas encore relue. | Des erreurs de genre sont possibles. Il faut faire relire un échantillon (100 lignes) avant de citer les chiffres comme définitifs. |
| Genres CA : tirés des étiquettes d'OpenITI, présentes sur 58 % des œuvres seulement ; les œuvres de genre mixte sont mises de côté. | Les œuvres CA étudiées ne représentent peut-être pas tout le CA. |
| Les genres sont larges. « Religion » regroupe en CA le ḥadīth, le droit et l'exégèse, et en MSA surtout des essais et des fatwas modernes. | Même à genre égal, les sous-genres diffèrent encore. Le 0,72–0,78 reste un plafond haut de ce que le modèle sait faire sur la langue seule. |
| Peu d'auteurs dans certains tests : 18 auteurs MSA en religion, **5 auteurs CA** en pensée et sciences. | Le résultat « pensée et sciences » (0,97–0,99) n'est pas fiable et ne doit pas être commenté. Celui de religion a un intervalle large ([0,63 – 0,79]). |
| Le tableau croisé (entraînement sur un genre, test sur un autre) n'a pas d'intervalles de confiance, et les modèles par genre n'ont pas la même taille (449 à 5 302 passages). | Ne comparer que les grands écarts (par exemple 0,48 contre 0,99), pas les différences de quelques points. |
| Les partitions E3 sont rééquilibrées par genre : le test n'est pas le même que celui de E1-B. | Les scores par genre ne se comparent pas directement au 0,884 global ; seul le rappel par genre sur le test E1-B (53 % pour la MSA religieuse) s'y rapporte directement. |
| E3 est fait pour M1, M2, M3 et M4 ; le témoin « tous genres, même taille » n'est fait que pour M1 et M2. | Le biais de genre touche aussi CAMeLBERT (religion 0,83–0,85 contre 0,97 pour les lettres), mais moins fortement. Pour CAMeLBERT, on ne peut pas séparer l'effet du genre de celui de la taille de l'entraînement. |

### 2.3 bis CAMeLBERT sur E1-B (M3 : 0,921 ; M4 : 0,926)

| Limite | Conséquence |
|---|---|
| CAMeLBERT-CA (M4) a été pré-entraîné sur OpenITI (Inoue et al., 2021), dans une version plus ancienne que la nôtre. | M4 a pu voir pendant son pré-entraînement des textes CA de notre test : son score peut être un peu surestimé. Ce n'est pas le cas de M3, pré-entraîné sur de l'arabe moderne, qui fait presque aussi bien. |
| Un seul entraînement par modèle (une graine), réglages fixés a priori (taux d'apprentissage 2e-5, 3 époques, lots de 16). | L'écart entre M3 et M4 (0,005) n'est pas interprétable. L'écart avec M1 (environ 4 points) est plus grand que la variation attendue d'un entraînement à l'autre, mais il n'a pas été mesuré. |
| Les modèles simples n'ont que le paramètre C réglé (voir 1.7). | Une partie de l'écart avec CAMeLBERT pourrait venir de réglages moins poussés pour M1 et M2. |
| L'erreur reste déséquilibrée : 465 MSA classés CA contre 182 CA classés MSA (M3). | Même avec CAMeLBERT, le modèle se trompe surtout sur la MSA. |
| Les modèles de type BERT ne donnent pas de liste de traits simple à lire. | On ne sait pas sur quoi CAMeLBERT s'appuie ; l'analyse des traits (E6) porte sur M2 et M5. |

### 2.4 E5 : courbe d'apprentissage (M1 : 0,806 avec 100 passages, 0,884 avec tout)

| Limite | Conséquence |
|---|---|
| Trois tirages seulement jusqu'à 1 000 passages, un seul au-delà. | La forme générale de la courbe est fiable ; un écart d'un point entre deux tailles voisines ne l'est pas. |
| Les sous-ensembles gardent le mélange de genres du corpus. | Le score élevé avec 100 passages s'explique en partie par le genre (E3) : avec peu de données, le modèle apprend d'abord « religieux = classique ». |
| CAMeLBERT : validation réduite à 1 000 passages par classe, 10 époques jusqu'à 1 000 passages, et choix de la meilleure époque sur la validation. | Ce choix d'époque est un réglage que M1 et M2 n'ont pas ; il avantage un peu CAMeLBERT avec peu de données. L'écart (8 à 10 points à 100 passages) reste bien plus grand que cet effet. |
| M4 a pu voir des textes de notre test pendant son pré-entraînement sur OpenITI. | Son excellent score avec 100 passages (0,91) peut en partie venir de là. M3, pré-entraîné sur de l'arabe moderne, obtient 0,88 : la conclusion H2 tient sans M4. |
| Le test est le même pour toutes les tailles. | Toute la courbe dépend des 410 auteurs de ce test (voir 1.5). |

### 2.5 Mots les plus discriminants (M2)

| Limite | Conséquence |
|---|---|
| Ce sont les poids d'un modèle linéaire : ils montrent les mots auxquels le modèle donne du poids, pas la raison de chaque décision. | Ce n'est pas une preuve qu'un mot est un « trait de la MSA » ; seulement qu'il est associé à une classe dans ce corpus. |
| Seuls les 30 premiers traits de chaque classe sont regardés, pour M2 (mots) et M5 (sous-mots). | Les traits de M1 (caractères), le modèle principal, n'ont pas été analysés. |
| Plusieurs mots relèvent du genre ou du contenu (« مصر », « سنة », « تاريخ », « اللي »). | La liste mélange langue et genre : il faut les séparer dans l'analyse (E6). |

### 2.6 Formule de bénédiction chiite

| Limite | Conséquence |
|---|---|
| Petits effectifs : 54 passages MSA de test contiennent la formule. | Le 28 % de passages MSA bien classés avec la formule est fragile. |
| On ne mesure qu'une formule. | D'autres marqueurs religieux ou confessionnels peuvent jouer le même rôle sans avoir été cherchés. |
| Le score des passages MSA avec la formule a beaucoup changé d'une version à l'autre (61 % en v2, 28 % en v3), en changeant seulement les auteurs du test. | Ce chiffre dépend de quelques auteurs : il illustre une difficulté, il ne la mesure pas. Utiliser les chiffres de v3 (`results/metrics/E1B_M1_formule.json`). |

### 2.7 Correction D14 (0,886 → 0,892 à modèles égaux)

| Limite | Conséquence |
|---|---|
| Les 26 textes ont été trouvés en lisant les titres pendant l'annotation des genres, pas par une recherche systématique. | La liste n'est sûrement pas complète. Le bruit d'étiquetage restant est inconnu (voir 1.1). |
| On n'a cherché que dans un sens : des textes anciens rangés en MSA. | L'inverse (introductions ou notes modernes longues dans des éditions de textes CA) n'a pas été vérifié. |
| Les cas douteux ont été tranchés par une seule personne. | Une partie des décisions (traductions modernes gardées, études avec de longues citations exclues) se discute. |

### 2.8 E4 : test externe (M1 : KSUCCA 93,7 % classés CA ; presse 99,5 % classés MSA ; F1 macro 0,964 sur l'ensemble)

| Limite | Conséquence |
|---|---|
| KSUCCA vient surtout de shamela.ws, comme une grande partie d'OpenITI ; environ 60 % de ses livres sont d'auteurs vus à l'entraînement (D15). | Ce n'est pas un test indépendant : il montre que le modèle ne dépend pas de la préparation des textes d'OpenITI, pas qu'il reconnaît le classique dans des textes nouveaux. |
| On retire seulement le texte déjà vu mot pour mot (8-grammes, seuil de 20 %) ; la correspondance des auteurs entre les deux corpus est approximative. | Des passages d'œuvres très proches (autres éditions, abrégés) peuvent rester. Le score est plutôt optimiste. |
| Les deux corpus extérieurs sont plus faciles que notre test : classique surtout religieux d'un côté, presse de l'autre. | Le F1 macro de 0,96 sur l'ensemble est plus haut que celui du test E1-B (0,88) à cause de la composition des corpus, pas parce que le modèle généralise mieux. |
| La presse vient d'un seul corpus (Abu El-Khair, surtout des années 2000) et d'un échantillon de 5 000 articles ; la licence n'est pas précisée (D16). | Les journaux sont inégalement représentés (16 passages pour Sabanews, 500 pour les plus gros). Le corpus sert seulement à l'évaluation et n'est pas redistribué. |
| L'intervalle de la presse est calculé sur 10 journaux seulement. | Il est sans doute trop étroit. |
| Seuls M1 et M2 ont été testés. | CAMeLBERT n'est pas testé hors d'OpenITI (il faudrait le réentraîner : environ 2 h 45 par modèle). |
| Les genres rares (moins de 100 passages) reposent sur 1 à 3 auteurs. | Leurs scores ne sont pas interprétables un par un. |

## 3. Ce qui reste à faire pour lever ces limites

Par ordre d'importance :

1. **Test externe sur de la MSA religieuse ou savante hors d'OpenITI** : E4 (2.8) montre que la presse est bien reconnue, mais c'est le cas facile ; la MSA difficile (religieuse) n'a été testée que dans OpenITI.
2. **Relecture humaine** : 100 passages pour le bruit d'étiquetage (1.1, 2.7) et 100 lignes de l'annotation des genres (2.3).
3. **Plusieurs graines pour CAMeLBERT** (partition et entraînement) (1.5, 2.3 bis).
4. **Retirer les étiquettes de mètre sans deux-points** si les passages sont reconstruits (2.2).
