# Glossaire

Les termes utilisés dans le projet, expliqués simplement.

## La langue

**Arabe classique (CA)** — la langue écrite des textes anciens, fixée à l'époque du Coran (VIIe siècle) et employée jusqu'au XIXe siècle : poésie, histoire, droit, théologie, grammaire.

**Arabe standard moderne (MSA)** — la langue écrite actuelle, commune à tous les pays arabes : presse, livres, école, administration. Elle vient de l'arabe classique, modernisé à partir du XIXe siècle (la *nahḍa*, « renaissance »). Les différences avec le classique portent surtout sur le vocabulaire et le style.

**Dialectes** — les langues parlées au quotidien (marocain, égyptien, libanais…). Ils ne font pas partie du projet.

**Hégire (H)** — le calendrier musulman, qui commence en 622. Les années y sont un peu plus courtes que dans le calendrier grégorien : 1200 H correspond à 1786, 1350 H à 1932.

**Ḥarakāt** — les petits signes placés au-dessus ou au-dessous des lettres pour noter les voyelles. On les écrit rarement, sauf dans le Coran ou les textes pour enfants.

**Ḥadīth** — paroles et actes rapportés du Prophète. Un même ḥadīth apparaît souvent dans plusieurs recueils, d'où des textes en double.

## Les données

**Corpus** — un grand ensemble de textes rassemblés pour être étudiés.

**OpenITI** — *Open Islamicate Texts Initiative*, une bibliothèque numérique de plusieurs milliers de textes arabes, persans et autres, du VIIe siècle à aujourd'hui. C'est notre source principale.

**Métadonnées** — les informations sur un texte (auteur, date, titre, source), par opposition au texte lui-même.

**Œuvre** et **version** — une œuvre est un livre ; une version est une numérisation particulière de ce livre. Nous gardons une seule version par œuvre.

**Passage** — un extrait de 100 mots consécutifs tiré d'une œuvre. C'est l'unité que le modèle doit classer.

**Étiquette** (ou classe) — la bonne réponse associée à un passage : `CA` ou `MSA`.

**Manifeste** — un fichier qui liste les identifiants des passages ou des œuvres utilisés, sans le texte. Il permet de reproduire exactement les mêmes expériences.

**Doublon** — un passage qui apparaît plusieurs fois, par exemple une même citation dans deux livres.

## L'apprentissage automatique

**Modèle** (ou classifieur) — un programme qui apprend, à partir d'exemples étiquetés, à prédire l'étiquette de nouveaux textes.

**Entraînement / validation / test** — les trois groupes de passages, appelés **partitions** :
- l'**entraînement** sert à apprendre ;
- la **validation** sert à régler le modèle (choisir ses paramètres) ;
- le **test** sert à la note finale, sur des passages que le modèle n'a jamais vus.

**Fuite de données** — quand une information du test se retrouve, directement ou non, dans l'entraînement. Le score est alors trop optimiste. Exemple : des passages du même livre en entraînement et en test.

**Biais d'auteur** — le modèle apprend à reconnaître le style de certains auteurs au lieu de la langue. Pour l'éviter, un même auteur n'est jamais à la fois en entraînement et en test.

**n-gramme** — une suite de *n* éléments consécutifs. Pour « كتاب », les n-grammes de 2 caractères sont « كت », « تا », « اب ». Les n-grammes de mots sont des suites de mots.

**SVM** et **régression logistique** — deux méthodes classiques et rapides pour apprendre à séparer deux classes à partir de n-grammes. La régression logistique permet de voir facilement quels mots pèsent le plus dans la décision.

**CAMeLBERT** — un grand modèle de langue déjà entraîné sur des milliards de mots arabes (une version sur la MSA, une sur l'arabe classique). On l'adapte ensuite à notre tâche : c'est l'**affinage** (*fine-tuning*).

**Baseline** — un modèle de référence très simple (par exemple, répondre au hasard), pour vérifier que les vrais modèles font mieux.

**Graine aléatoire** (*seed*) — un nombre qui fixe les tirages au hasard, pour obtenir les mêmes résultats à chaque exécution.

## L'évaluation

**Exactitude** (*accuracy*) — la part de passages bien classés.

**Précision** et **rappel** — pour une classe donnée, la précision est la part de bonnes réponses parmi les passages que le modèle a mis dans cette classe ; le rappel est la part des passages de cette classe que le modèle a retrouvés.

**F1** — la moyenne entre précision et rappel. Le **F1 macro**, notre mesure principale, est la moyenne des F1 des deux classes.

**Intervalle de confiance** — la marge d'incertitude autour d'un score.

## Les codes du projet

| Code | Signification |
|---|---|
| M0 | baseline naïve |
| M1 | n-grammes de caractères + SVM |
| M2 | n-grammes de mots + régression logistique |
| M3 | CAMeLBERT, version MSA |
| M4 | CAMeLBERT, version arabe classique |
| E1 | biais d'auteur : partition aléatoire (E1-A) contre partition par auteur (E1-B) |
| E2 | influence de la ponctuation et des conventions d'édition |
| E3 | influence du genre et du thème |
| E4 | test sur d'autres corpus (KSUCCA pour le classique, presse Abu El-Khair pour la MSA) |
| E5 | performances avec peu de données |
| E6 | analyse des mots discriminants et des erreurs |
| D01, D02… | décisions numérotées, voir `docs/decisions.md` |
