# Bilan d'étape — partie D (code)

**Date :** 2 décembre 2026
**Branche :** `anes`

## En une phrase

Le corpus est prêt, les premiers modèles tournent et atteignent un F1 macro d'environ 0,88 sur des auteurs jamais vus ; l'analyse des résultats a déjà permis de repérer et corriger un raccourci que le modèle utilisait.

## 1. Ce qui est fait

| Étape | Résultat |
|---|---|
| Audit d'OpenITI | assez de textes MSA dans OpenITI : on peut se passer de la presse et de Wikipédia |
| Sélection des œuvres | 2 240 auteurs CA, 566 auteurs MSA, 7 426 œuvres |
| Nettoyage et découpage | 200 276 passages de 100 mots |
| Partitions | entraînement 41 310 passages, validation 9 320, test 8 790 ; autant de CA que de MSA ; un auteur n'est jamais dans deux partitions |
| Modèles M0, M1, M2 | entraînés et évalués |
| Expérience E1 (biais d'auteur) | faite |
| Expérience E5 (courbe d'apprentissage) | en cours de calcul |
| Documentation | `README.md`, `docs/pipeline.md`, `docs/decisions.md`, `docs/glossaire.md` |

## 2. Ce que les données nous ont appris

Ces points sont détaillés dans `docs/decisions.md` (numéros entre parenthèses). Ils sont directement utilisables dans la partie 5 du rapport et dans les limites.

1. **OpenITI suffit pour les deux classes (D01).** Garder une seule source évite que le modèle reconnaisse la source ou le thème (classique religieux contre presse moderne) au lieu de la langue. KSUCCA et OSIAN restent prévus comme tests externes (E4).
2. **La date 1450 H est une date conventionnelle (D03).** OpenITI l'attribue aux auteurs vivants ou non datés, y compris des collectifs, des institutions et des sites web, qu'on a exclus.
3. **Des textes classiques sont rangés sous le nom de leur éditeur moderne (D04).** Par exemple, un commentaire d'Ibn Ḥajar (mort en 852 H) classé sous un éditeur daté 1450 H. Sans correction, il serait compté MSA. 41 textes exclus.
4. **Les textes d'OpenITI n'ont pas de voyelles (D07).** Le biais de vocalisation prévu dans la présentation ne se pose pas. L'expérience E2 portera plutôt sur la ponctuation.
5. **Les conventions d'édition trahissent la classe (D08, D12).** La MSA contient deux fois plus de chiffres, quatre fois plus d'appels de note, des références comme « (ج 3 ص 45) » ; le classique contient plus de références coraniques ajoutées par les éditeurs. Tout cela est retiré des textes.

## 3. Premiers résultats (version 1)

F1 macro sur le test (de 0 à 1 ; le hasard donne 0,5). Entre crochets, l'intervalle de confiance à 95 %.

| Modèle | E1-A : partition au hasard | E1-B : partition par auteur |
|---|---:|---:|
| M0 : au hasard | 0,51 | 0,51 |
| M1 : caractères + SVM | 0,882 [0,870 – 0,893] | 0,886 [0,860 – 0,911] |
| M2 : mots + régression logistique | 0,887 [0,876 – 0,897] | 0,879 [0,854 – 0,903] |

**Ce qu'on en tire :**

- **Les modèles simples marchent bien** : environ 0,88 sur des auteurs qu'ils n'ont jamais vus (question Q1).
- **Pas de biais d'auteur mesurable (E1, hypothèse H3 non confirmée).** Le score est le même que les auteurs du test soient connus ou non. Explication probable : avec plus de 2 000 auteurs et au plus 100 passages chacun, le modèle ne peut pas mémoriser les auteurs. C'est l'inverse d'Alhathloul & Ahmad (2026), qui perdaient 16 points sur des auteurs inédits.
- **Le modèle utilisait un raccourci.** Les mots les plus typiques de la MSA selon M2 étaient « (مسألة », « ص », « (ج ص » : des restes de références bibliographiques. Ils ont été retirés (D12) et les résultats sont en cours de recalcul. Les mots typiques du classique, eux, sont de vrais traits de la langue : « حدثنا », « ثنا » (formules de transmission des ḥadīth), « قوله », « فصل ».

Ce dernier point montre pourquoi l'analyse des traits (E6) est indispensable : sans elle, le score de 0,88 aurait été accepté tel quel.

## 4. Version corrigée (après D12)

*En cours de calcul. Cette section sera complétée avec les nouveaux scores d'E1 et la courbe d'apprentissage d'E5.*

## 5. Ce dont on a besoin de l'équipe

| Qui | Quoi | Pourquoi |
|---|---|---|
| Toute l'équipe | Relire et valider les décisions D01 à D12 (`docs/decisions.md`) | Elles engagent le rapport |
| Marc | Relire la branche `anes` et décider quand la fusionner dans `main` | Le README a été réécrit |
| B | Interpréter les 30 mots les plus typiques de chaque classe (`results/metrics/*_M2_traits.csv`) une fois la version corrigée prête | Partie E6 du rapport |
| B et C | Annoter les genres des œuvres ; OpenITI fournit déjà des catégories (étiquettes de la Shamela) à vérifier | Expérience E3 |
| C | Trouver l'arabophone pour relire 100 passages | Mesurer les erreurs d'étiquetage |
| C | Classer 50 erreurs du meilleur modèle ; les prédictions sont dans `results/predictions/` | Partie E6 du rapport |
| A | Brouillon de la partie 1 pour le 4 décembre | Calendrier |

## 6. Prochaines étapes (partie D)

1. Finir le recalcul après D12 et compléter la section 4.
2. Expérience E2 : avec et sans ponctuation.
3. Modèles CAMeLBERT (M3, M4) sur Colab, comparés aux modèles simples, y compris avec peu de données (Q2).
4. Si le temps le permet : test externe sur KSUCCA et OSIAN (E4).
