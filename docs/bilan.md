# Bilan d'étape — partie D (code)

**Date :** 2 décembre 2026
**Branche :** `anes`

## En une phrase

Le corpus est prêt, les modèles simples atteignent un F1 macro de 0,88 sur des auteurs jamais vus (0,78 avec seulement 100 exemples par classe), sans biais d'auteur mesurable ; l'analyse des mots discriminants a permis de repérer et retirer un raccourci, et en signale deux autres à traiter.

## 1. Ce qui est fait

| Étape | Résultat |
|---|---|
| Audit d'OpenITI | assez de textes MSA dans OpenITI : on peut se passer de la presse et de Wikipédia |
| Sélection des œuvres | 2 240 auteurs CA, 566 auteurs MSA, 7 426 œuvres |
| Nettoyage et découpage | 200 256 passages de 100 mots |
| Partitions | entraînement 41 302 passages, validation 9 316, test 8 788 ; autant de CA que de MSA ; un auteur n'est jamais dans deux partitions |
| Modèles M0, M1, M2 | entraînés et évalués |
| Expérience E1 (biais d'auteur) | faite |
| Expérience E5 (courbe d'apprentissage) | faite pour M1 et M2 |
| Documentation | `README.md`, `docs/pipeline.md`, `docs/decisions.md`, `docs/glossaire.md` |

## 2. Ce que les données nous ont appris

Ces points sont détaillés dans `docs/decisions.md` (numéros entre parenthèses). Ils sont directement utilisables dans la partie 5 du rapport et dans les limites.

1. **OpenITI suffit pour les deux classes (D01).** Garder une seule source évite que le modèle reconnaisse la source ou le thème (classique religieux contre presse moderne) au lieu de la langue. KSUCCA et OSIAN restent prévus comme tests externes (E4).
2. **La date 1450 H est une date conventionnelle (D03).** OpenITI l'attribue aux auteurs vivants ou non datés, y compris des collectifs, des institutions et des sites web, qu'on a exclus.
3. **Des textes classiques sont rangés sous le nom de leur éditeur moderne (D04).** Par exemple, un commentaire d'Ibn Ḥajar (mort en 852 H) classé sous un éditeur daté 1450 H. Sans correction, il serait compté MSA. 41 textes exclus.
4. **Les textes d'OpenITI n'ont pas de voyelles (D07).** Le biais de vocalisation prévu dans la présentation ne se pose pas. L'expérience E2 portera plutôt sur la ponctuation.
5. **Les conventions d'édition trahissent la classe (D08, D12).** La MSA contient deux fois plus de chiffres, quatre fois plus d'appels de note, des références comme « (ج 3 ص 45) » ; le classique contient plus de références coraniques ajoutées par les éditeurs. Tout cela est retiré des textes.

## 3. Premiers résultats (version 1, avant D12)

Conservés dans `results/metrics/v1_avant_D12/` pour la comparaison. Les résultats à retenir sont ceux de la section 4.

F1 macro sur le test (de 0 à 1 ; le hasard donne 0,5). Entre crochets, l'intervalle de confiance à 95 %.

| Modèle | E1-A : partition au hasard | E1-B : partition par auteur |
|---|---:|---:|
| M0 : au hasard | 0,51 | 0,51 |
| M1 : caractères + SVM | 0,882 [0,870 – 0,893] | 0,886 [0,860 – 0,911] |
| M2 : mots + régression logistique | 0,887 [0,876 – 0,897] | 0,879 [0,854 – 0,903] |

**Ce qu'on en tire :**

- **Les modèles simples marchent bien** : environ 0,88 sur des auteurs qu'ils n'ont jamais vus (question Q1).
- **Pas de biais d'auteur mesurable (E1, hypothèse H3 non confirmée).** Le score est le même que les auteurs du test soient connus ou non. Explication probable : avec plus de 2 000 auteurs et au plus 100 passages chacun, le modèle ne peut pas mémoriser les auteurs. C'est l'inverse d'Alhathloul & Ahmad (2026), qui perdaient 16 points sur des auteurs inédits.
- **Le modèle utilisait un raccourci.** Les mots les plus typiques de la MSA selon M2 étaient « (مسألة », « ص », « (ج ص » : des restes de références bibliographiques. Ils ont été retirés (D12) et tout a été recalculé (section 4). Les mots typiques du classique, eux, sont de vrais traits de la langue : « حدثنا », « ثنا » (formules de transmission des ḥadīth), « قوله », « فصل ».

Ce dernier point montre pourquoi l'analyse des traits (E6) est indispensable : sans elle, le score de 0,88 aurait été accepté tel quel.

## 4. Version corrigée (après D12)

Après le retrait des références bibliographiques, les passages, les partitions et les modèles ont été recalculés (200 256 passages, 67 doublons supprimés).

### E1 : biais d'auteur

| Modèle | E1-A : partition au hasard | E1-B : partition par auteur |
|---|---:|---:|
| M0 : au hasard | 0,507 | 0,510 |
| M1 : caractères + SVM | 0,882 [0,869 – 0,894] | **0,884** [0,856 – 0,909] |
| M2 : mots + régression logistique | 0,884 [0,873 – 0,894] | 0,875 [0,846 – 0,901] |

- **Les scores n'ont presque pas bougé** par rapport à la version 1 (écarts inférieurs à 0,01). Les références bibliographiques ne faisaient donc pas le score : le modèle s'appuie surtout sur autre chose.
- **Toujours pas de biais d'auteur** : E1-A et E1-B donnent le même score, dans la marge d'incertitude.
- **Le modèle reconnaît mieux le classique que la MSA** : en E1-B, M1 retrouve 92 % des passages CA et 85 % des passages MSA. Une partie des textes MSA d'OpenITI est écrite dans un registre proche du classique, ce qui était attendu (savants religieux modernes).

### E5 : combien de données faut-il ?

F1 macro sur le test E1-B, selon le nombre de passages d'entraînement par classe (moyenne sur trois tirages jusqu'à 1 000).

| Passages par classe | 100 | 250 | 500 | 1 000 | 3 000 | 10 000 | 20 651 (tout) |
|---|---:|---:|---:|---:|---:|---:|---:|
| M1 | 0,782 | 0,814 | 0,834 | 0,853 | 0,870 | 0,881 | 0,884 |
| M2 | 0,755 | 0,786 | 0,809 | 0,832 | 0,856 | 0,866 | 0,876 |

![Courbe d'apprentissage](../results/figures/E5_courbe.png)

- **Avec seulement 100 passages par classe, M1 atteint déjà 0,78** : la différence entre les deux variétés est en grande partie visible au niveau des caractères.
- **Le score monte vite jusqu'à 1 000 passages, puis plafonne** autour de 0,88 : ajouter des données n'apporte presque plus rien au-delà de 10 000.
- **M1 est un peu meilleur que M2 à toutes les tailles**, surtout avec peu de données.
- Ces chiffres serviront de référence pour CAMeLBERT (question Q2 : un modèle pré-entraîné fait-il mieux avec peu de données ?).

### Mots les plus discriminants (M2, E1-B)

- **CA** : « حدثنا », « ثنا », « نا » (transmission des ḥadīth), « قوله », « قال », « فصل », « فأما », « وقيل », « هاهنا », « بخلاف ».
- **MSA** : « عندما », « منذ », « حينما », « بينما », « ولكن », « أمام », « ماذا », « الحياة », « القرن ».

Ce sont de vrais traits de la langue, très différents de la version 1. Il reste toutefois trois sortes d'indices qui ne relèvent pas de la variété de langue (D13) :

1. **des restes de références** : « ج » seul (tome sans page), « و و » (de « 3 و 4 »), « سنة » (année dont le chiffre a été retiré) ;
2. **un biais de courant religieux** : « وآله وسلم », « عليه وآله », formule de bénédiction surtout chiite, très présente dans les textes modernes d'OpenITI ; le modèle associe en partie « chiite » à « moderne » ;
3. **des indices de genre** : « ترجمه » (traductions), « اللي » (dialecte dans les romans).

Fichiers complets : `results/metrics/E1B_M2_traits.csv` (30 traits par classe).

## 5. Ce dont on a besoin de l'équipe

| Qui | Quoi | Pourquoi |
|---|---|---|
| Toute l'équipe | Relire et valider les décisions D01 à D13 (`docs/decisions.md`) | Elles engagent le rapport |
| Toute l'équipe | Décider si on retire aussi les derniers restes de références et la formule « عليه وآله » (D13) | Choix de méthode |
| Marc | Relire la branche `anes` et décider quand la fusionner dans `main` | Le README a été réécrit |
| B | Interpréter les 30 mots les plus typiques de chaque classe (`results/metrics/E1B_M2_traits.csv`) | Partie E6 du rapport |
| B et C | Annoter les genres des œuvres ; OpenITI fournit déjà des catégories (étiquettes de la Shamela) à vérifier | Expérience E3 |
| C | Trouver l'arabophone pour relire 100 passages | Mesurer les erreurs d'étiquetage |
| C | Classer 50 erreurs du meilleur modèle ; les prédictions sont dans `results/predictions/` | Partie E6 du rapport |
| A | Brouillon de la partie 1 pour le 4 décembre | Calendrier |

## 6. Prochaines étapes (partie D)

1. Selon la décision de l'équipe sur D13 : retirer les derniers restes de références et recalculer.
2. Expérience E2 : avec et sans ponctuation.
3. Modèles CAMeLBERT (M3, M4) sur Colab, comparés aux modèles simples, y compris avec peu de données (Q2).
4. Si le temps le permet : test externe sur KSUCCA et OSIAN (E4).
