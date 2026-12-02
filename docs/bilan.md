# Bilan d'étape — partie D (code)

**Date :** 2 décembre 2026
**Branche :** `anes`

## En une phrase

Le corpus est prêt, les modèles simples atteignent un F1 macro de 0,886 sur des auteurs jamais vus (0,78 avec seulement 100 exemples par classe), sans biais d'auteur mesurable ; l'analyse des mots discriminants a permis de repérer et retirer des raccourcis liés à l'édition des textes.

## 1. Ce qui est fait

| Étape | Résultat |
|---|---|
| Audit d'OpenITI | assez de textes MSA dans OpenITI : on peut se passer de la presse et de Wikipédia |
| Sélection des œuvres | 2 240 auteurs CA, 566 auteurs MSA, 7 426 œuvres |
| Nettoyage et découpage | 200 255 passages de 100 mots |
| Partitions | entraînement 41 312 passages, validation 9 316, test 8 788 ; autant de CA que de MSA ; un auteur n'est jamais dans deux partitions |
| Modèles M0, M1, M2 | entraînés et évalués |
| Expérience E1 (biais d'auteur) | faite |
| Expérience E5 (courbe d'apprentissage) | faite pour M1 et M2 |
| Expérience E2 (avec et sans ponctuation) | faite pour M1 et M2 |
| Documentation | `README.md`, `docs/pipeline.md`, `docs/decisions.md`, `docs/glossaire.md` |

## 2. Ce que les données nous ont appris

Ces points sont détaillés dans `docs/decisions.md` (numéros entre parenthèses). Ils sont directement utilisables dans la partie 5 du rapport et dans les limites.

1. **OpenITI suffit pour les deux classes (D01).** Garder une seule source évite que le modèle reconnaisse la source ou le thème (classique religieux contre presse moderne) au lieu de la langue. KSUCCA et OSIAN restent prévus comme tests externes (E4).
2. **La date 1450 H est une date conventionnelle (D03).** OpenITI l'attribue aux auteurs vivants ou non datés, y compris des collectifs, des institutions et des sites web, qu'on a exclus.
3. **Des textes classiques sont rangés sous le nom de leur éditeur moderne (D04).** Par exemple, un commentaire d'Ibn Ḥajar (mort en 852 H) classé sous un éditeur daté 1450 H. Sans correction, il serait compté MSA. 41 textes exclus.
4. **Les textes d'OpenITI n'ont pas de voyelles (D07).** Le biais de vocalisation prévu dans la présentation ne se pose pas. L'expérience E2 portera plutôt sur la ponctuation.
5. **Les conventions d'édition trahissent la classe (D08, D12, D13).** La MSA contient deux fois plus de chiffres, quatre fois plus d'appels de note, des références comme « (ج 3 ص 45) » ; le classique contient plus de références coraniques ajoutées par les éditeurs. Tout cela est retiré des textes.

## 3. Premiers résultats (version 1, avant D12)

Conservés dans `results/metrics/v1_avant_D12/` pour la comparaison. Les résultats à retenir sont ceux de la section 4.

F1 macro sur le test (de 0 à 1 ; le hasard donne 0,5). Entre crochets, l'intervalle de confiance à 95 %.

| Modèle | E1-A : partition au hasard | E1-B : partition par auteur |
|---|---:|---:|
| M0 : au hasard | 0,51 | 0,51 |
| M1 : caractères + SVM | 0,882 [0,870 – 0,893] | 0,886 [0,860 – 0,911] |
| M2 : mots + régression logistique | 0,887 [0,876 – 0,897] | 0,879 [0,854 – 0,903] |

Les mots les plus typiques de la MSA selon M2 étaient alors « (مسألة », « ص », « (ج ص » : des restes de références bibliographiques. C'est ce qui a conduit aux corrections D12 et D13. Cet exemple montre pourquoi l'analyse des traits (E6) est indispensable : sans elle, le score aurait été accepté tel quel.

## 4. Résultats actuels (après D12 et D13)

Après le retrait des références bibliographiques (D12), puis des tomes cités seuls et des intervalles de numéros (D13), les passages, les partitions et les modèles ont été recalculés (200 255 passages, 62 doublons supprimés).

### E1 : biais d'auteur

| Modèle | E1-A : partition au hasard | E1-B : partition par auteur |
|---|---:|---:|
| M0 : au hasard | 0,506 | 0,510 |
| M1 : caractères + SVM | 0,877 [0,865 – 0,888] | **0,886** [0,857 – 0,911] |
| M2 : mots + régression logistique | 0,880 [0,868 – 0,890] | 0,878 [0,851 – 0,902] |

- **Les modèles simples marchent bien** : 0,886 sur des auteurs qu'ils n'ont jamais vus (question Q1).
- **Les corrections n'ont presque pas changé le score** (écarts inférieurs à 0,01). Les références ne faisaient donc pas le score, mais elles faussaient la liste des traits discriminants.
- **Pas de biais d'auteur mesurable (hypothèse H3 non confirmée).** Le score est le même que les auteurs du test soient connus ou non. Explication probable : avec plus de 2 000 auteurs et au plus 100 passages chacun, le modèle ne peut pas mémoriser les auteurs. C'est l'inverse d'Alhathloul & Ahmad (2026), qui perdaient 16 points sur des auteurs inédits.
- **Le modèle reconnaît mieux le classique que la MSA** : en E1-B, M1 retrouve 92 % des passages CA et 85 % des passages MSA. Une partie des textes MSA d'OpenITI est écrite dans un registre proche du classique (savants religieux modernes), ce qui était attendu.

### E5 : combien de données faut-il ?

F1 macro sur le test E1-B, selon le nombre de passages d'entraînement par classe (moyenne sur trois tirages jusqu'à 1 000).

| Passages par classe | 100 | 250 | 500 | 1 000 | 3 000 | 10 000 | 20 656 (tout) |
|---|---:|---:|---:|---:|---:|---:|---:|
| M1 | 0,778 | 0,808 | 0,831 | 0,845 | 0,858 | 0,877 | 0,886 |
| M2 | 0,753 | 0,787 | 0,812 | 0,828 | 0,852 | 0,870 | 0,878 |

![Courbe d'apprentissage](../results/figures/E5_courbe.png)

- **Avec seulement 100 passages par classe, M1 atteint déjà 0,78** : la différence entre les deux variétés est en grande partie visible au niveau des caractères.
- **Le score monte vite jusqu'à 1 000 passages, puis progresse lentement** jusqu'à 0,886 : passer de 10 000 à 20 000 passages n'apporte qu'un point.
- **M1 est un peu meilleur que M2 à toutes les tailles**, surtout avec peu de données.
- Ces chiffres serviront de référence pour CAMeLBERT (question Q2 : un modèle pré-entraîné fait-il mieux avec peu de données ?).

### E2 : le modèle dépend-il de la ponctuation ?

La ponctuation d'OpenITI est en grande partie ajoutée par les éditeurs modernes, y compris dans les textes classiques. Si le modèle s'en servait beaucoup, il apprendrait des conventions d'édition plutôt que la langue. On a donc réentraîné les modèles sur les mêmes passages, sans aucune ponctuation (partition E1-B).

| Modèle | Avec ponctuation | Sans ponctuation | Écart |
|---|---:|---:|---:|
| M1 : caractères + SVM | 0,886 [0,857 – 0,911] | 0,878 [0,849 – 0,904] | −0,008 |
| M2 : mots + régression logistique | 0,878 [0,851 – 0,902] | 0,874 [0,847 – 0,901] | −0,004 |

- **La ponctuation n'apporte presque rien** : moins d'un point de perte, bien à l'intérieur des intervalles de confiance. Le modèle s'appuie donc sur les mots et les caractères, pas sur l'édition.
- **Pourtant, la ponctuation diffère entre les classes.** Dans l'entraînement, un passage MSA de 100 mots contient en moyenne 6,2 virgules et 2,8 points, contre 4,7 et 1,6 pour un passage CA ; les points d'interrogation et d'exclamation sont trois fois plus fréquents en MSA ; les deux-points sont deux fois plus fréquents en CA (« قال : »). Ces différences existent, mais le modèle n'en a pas besoin.
- **Les mots discriminants restent les mêmes** sans ponctuation (« قال », « ثنا », « حدثنا », « قوله » pour le CA).
- **Conséquence pour la suite** : garder la version avec ponctuation comme version principale est sans risque. Pour CAMeLBERT, on pourra faire la même comparaison.

Fichiers : `results/metrics/E1B_text_nopunct.json`, `results/metrics/E1B_text_nopunct_M2_traits.csv`.

### Mots les plus discriminants (M2, E1-B)

- **CA** : « حدثنا », « ثنا », « نا » (formules de transmission des ḥadīth), « قال », « قوله », « فصل », « فأما », « وقيل », « ويقال », « بخلاف », « المصنف ».
- **MSA** : « عندما », « منذ », « بينما », « ولكن », « ولكنه », « أمام », « قائلا », « الحياة », « القرن », « الحكومة », « عهد ».

Ce sont pour l'essentiel de vrais traits de la langue : connecteurs et tournures modernes d'un côté, formules de transmission et de commentaire de l'autre. Quelques traits relèvent plutôt du genre ou du contenu, à discuter dans l'analyse (E6) :

- « ترجمه » (traductions modernes), « سنة » et « تاريخ » (ouvrages d'histoire modernes) ;
- « الطبري », « الحاكم رحمه » : ouvrages modernes consacrés à des savants anciens ;
- « و و » : listes de lettres dans quelques dictionnaires (60 passages en tout).

Fichiers complets : `results/metrics/E1B_M2_traits.csv` (30 traits par classe).

### La formule de bénédiction chiite

« صلى الله عليه وآله وسلم » figurait parmi les traits MSA de M2. On a vérifié si le modèle s'en servait comme raccourci (`src/analyse_formule.py`).

| | CA | MSA |
|---|---:|---:|
| Passages d'entraînement contenant la formule | 3,1 % | 3,0 % |
| M1 : passages bien classés, avec la formule | 79 % | 61 % |
| M1 : passages bien classés, sans la formule | 93 % | 86 % |

- **La formule est aussi fréquente dans les deux classes** (il y a beaucoup de textes chiites anciens aussi) : elle ne peut pas servir de raccourci à elle seule.
- **Les passages qui la contiennent sont plus difficiles** dans les deux classes : ce sont des textes religieux chiites des deux époques, au style proche.
- **Ils expliquent peu d'erreurs** : 85 erreurs sur 1 002 pour M1 (8,5 %).

Conclusion : ce n'est pas un raccourci, mais un sous-ensemble difficile où classique et moderne se ressemblent. À mentionner dans l'analyse des erreurs.

## 5. Ce dont on a besoin de l'équipe

| Qui | Quoi | Pourquoi |
|---|---|---|
| Toute l'équipe | Relire et valider les décisions D01 à D13 (`docs/decisions.md`) | Elles engagent le rapport |
| Marc | Relire la branche `anes` et décider quand la fusionner dans `main` | Le README a été réécrit |
| B | Interpréter les 30 mots les plus typiques de chaque classe (`results/metrics/E1B_M2_traits.csv`) | Partie E6 du rapport |
| B et C | Annoter les genres des œuvres ; OpenITI fournit déjà des catégories (étiquettes de la Shamela) à vérifier | Expérience E3 |
| C | Trouver l'arabophone pour relire 100 passages | Mesurer les erreurs d'étiquetage |
| C | Classer 50 erreurs du meilleur modèle (M1) ; les prédictions sont dans `results/predictions/E1B_M1.csv` | Partie E6 du rapport |
| A | Brouillon de la partie 1 pour le 4 décembre | Calendrier |

## 6. Prochaines étapes (partie D)

1. Modèles CAMeLBERT (M3, M4) sur Colab, comparés aux modèles simples, y compris avec peu de données (Q2).
2. Si le temps le permet : test externe sur KSUCCA et OSIAN (E4).
