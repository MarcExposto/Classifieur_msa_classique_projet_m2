# Journal des difficultés et des décisions

Chaque entrée : la difficulté rencontrée, la décision prise, sa justification et son statut.
Statuts : **proposée** (à valider par l'équipe), **validée**, **abandonnée**.

---

## D01 — Source du corpus d'entraînement

- **Date :** 02/12/2026
- **Difficulté :** la présentation (slide 18) prévoyait OpenITI et KSUCCA pour le classique, la presse et Wikipédia pour la MSA. Deux sources différentes par classe permettent au modèle de reconnaître la source (format, ponctuation, conventions de numérisation) et le thème (religieux contre journalistique) au lieu de la variété de langue.
- **Décision :** les deux classes viennent d'OpenITI. KSUCCA et OSIAN servent uniquement de tests externes (E4).
- **Justification :** une seule source limite les biais de provenance et de thème ; l'audit montre assez de textes MSA (551 auteurs après sélection).
- **Statut :** proposée.

## D02 — Version d'OpenITI

- **Date :** 02/12/2026
- **Difficulté :** le DOI du README (10.5281/zenodo.7764025) désigne l'ensemble des versions et renvoie toujours à la plus récente.
- **Décision :** on fixe la version **2025.1.9** (Primary Version, publiée le 12/02/2026, enregistrement Zenodo 18613982), avec le fichier `OpenITI_metadata_2025-1-9_pri.tsv`.
- **Justification :** reproductibilité ; une nouvelle version changerait le corpus.
- **Statut :** proposée.

## D03 — Date conventionnelle 1450 H

- **Date :** 02/12/2026
- **Difficulté :** OpenITI attribue la date 1450 H aux auteurs vivants ou non datés (258 auteurs de la classe MSA). Parmi eux figurent des entrées qui ne sont pas des auteurs : `MultipleAuthors`, `Anonymous`, des institutions (`DarIftaMisriyya`, `LajnaDaima`) et des sites web (`MawqicIslam`).
- **Décision :** les auteurs datés 1450 H sont gardés en MSA, sauf les entrées collectives, anonymes ou institutionnelles, exclues par une liste explicite (`NON_AUTEURS` dans `src/select_works.py`).
- **Justification :** ce sont bien des textes contemporains, mais une institution ou un collectif ne peut pas servir de groupe « auteur » pour le découpage par auteur.
- **Statut :** proposée.

## D04 — Textes classiques rangés sous le nom d'un éditeur moderne

- **Date :** 02/12/2026
- **Difficulté :** l'identifiant OpenITI porte parfois le nom de l'éditeur ou du commentateur moderne, alors que le texte est classique. Exemples : `1450CabdKarimKhudayr.SharhBulughMaram` (Ibn Hajar, mort en 852 H), `1420MuhammadNasirDinAlbani.SahihAdabMufrad` (al-Bukhari), `1377AhmadMuhammadShakir.BacithHathith` (Ibn Kathir). Étiquetés par la date de l'identifiant, ils seraient comptés MSA.
- **Décision :** un texte MSA est exclu si le champ `author_ar` mentionne un décès avant 1200 H, contient « مجهول » (inconnu), ou nomme un auteur classique connu. 41 versions exclues.
- **Justification :** éviter des textes classiques étiquetés MSA. Règle prudente : quelques textes modernes peuvent être exclus à tort (commentaires modernes de textes anciens), ce qui coûte peu vu le volume disponible.
- **Limite :** la règle ne repère que les cas visibles dans les métadonnées. La relecture par un arabophone mesurera le bruit restant.
- **Statut :** proposée.

## D05 — Autres exclusions

- **Date :** 02/12/2026
- **Décision :** exclusion de la période de transition (1200 à 1350 H, 761 versions), des textes à OCR non corrigé (485), des manuscrits (48, sans date d'auteur).
- **Justification :** transition : frontière CA/MSA floue (cahier des charges, § 3.3) ; OCR : les erreurs de reconnaissance seraient un indice parasite ; manuscrits : pas de date.
- **Statut :** proposée.

## D06 — Traductions modernes

- **Date :** 02/12/2026
- **Difficulté :** la classe MSA contient des traductions d'œuvres étrangères (notamment de la fondation Hindawi).
- **Décision :** gardées en MSA.
- **Justification :** leur langue est bien de la MSA et elles apportent de la littérature, genre commun aux deux classes.
- **Limite :** style de traduction possiblement différent de la MSA rédigée directement ; à signaler dans les limites et à surveiller dans l'analyse d'erreurs.
- **Statut :** proposée.

## D07 — Absence de vocalisation dans OpenITI

- **Date :** 02/12/2026
- **Difficulté :** sur un échantillon de 100 œuvres par classe, le taux de ḥarakāt est nul dans les deux classes : les versions principales d'OpenITI (étiquette `CLEANED_VERSION`) sont déjà dévocalisées.
- **Décision :** la suppression des ḥarakāt reste dans le prétraitement par sécurité, mais l'expérience E2 ne compare plus « avec ou sans voyelles ». Elle compare les passages avec et sans ponctuation (colonnes `text_clean` et `text_nopunct`).
- **Justification :** le biais de vocalisation prévu dans la présentation (slide 19) ne se pose pas avec ce corpus ; la ponctuation, ajoutée par les éditeurs modernes dans les deux classes, reste un indice éditorial possible.
- **Statut :** proposée.

## D08 — Ajouts éditoriaux qui trahissent la classe

- **Date :** 02/12/2026
- **Difficulté :** mesures pour 1 000 mots, sur 100 œuvres par classe :

  | Indice | CA | MSA |
  |---|---:|---:|
  | Chiffres | 33 | 73 |
  | Appels de note « (1) » | 0,5 | 2,3 |
  | Chiffre collé à un mot (appel de note) | 0,03 | 0,28 |
  | Références coraniques « [الحج: 52] » | 0,32 | 0,04 |
  | Mots en lettres latines | 2,0 | 4,2 |

  Ces indices viennent des éditions et des numérisations, pas de la langue : le modèle pourrait classer à partir d'eux.
- **Décision :** suppression dans tous les passages (`src/build_passages.py`) des chiffres, des appels de note, des références entre crochets contenant un chiffre, des lettres latines, des crochets, accolades et guillemets, et des noms de mètres poétiques ajoutés par les éditeurs (« البحر : طويل »). Le balisage OpenITI est retiré (pages, jalons `ms`, étiquettes `@…@`, séparateurs de vers `%~%`, titres `###`).
- **Conséquence :** le cahier des charges prévoyait ces traitements dans la variante P2 ; ils passent dans la version principale. Les dates disparaissent aussi (« سنة » reste seul).
- **Limite :** quelques défauts des fichiers sources restent (mots coupés, comme « ف ستقلت »).
- **Statut :** proposée.

## D09 — Découpage en passages

- **Date :** 02/12/2026
- **Décision :**
  - passages de 100 mots consécutifs, sans chevauchement, à l'intérieur d'une même section (entre deux titres `###`) ; la fin d'une section trop courte est ignorée ;
  - les 5 % du début et de la fin de chaque œuvre sont ignorés (introductions d'éditeur, index, tables) ;
  - 30 passages au plus par œuvre, tirés au hasard (graine 42) ; le plafond par auteur sera appliqué au moment du découpage en partitions.
- **Justification :** longueur fixée par le cahier des charges ; ne pas mélanger des sections éloignées ; limiter le volume (706 M de mots en CA) sans perdre la diversité des œuvres.
- **Statut :** proposée.

## D10 — Plafond par auteur et partitions

- **Date :** 02/12/2026
- **Difficulté :** quelques auteurs très productifs pèseraient beaucoup plus que les autres ; la classe CA compte environ 4 fois plus d'auteurs que la classe MSA ; un même texte peut apparaître dans plusieurs œuvres (ḥadīth, citations).
- **Décision (`src/split_dataset.py`) :**
  - suppression des passages au texte identique, toutes œuvres confondues ;
  - 100 passages au plus par auteur, tirés tour à tour dans chacune de ses œuvres ;
  - **E1-B** : les auteurs de chaque classe sont répartis 70 / 15 / 15 entre entraînement, validation et test (graine 42) ; aucun auteur ni aucune œuvre n'est partagé entre partitions, et le script s'arrête s'il en détecte ;
  - dans chaque partition, la classe la plus nombreuse est sous-échantillonnée pour avoir autant de passages CA que MSA ;
  - **E1-A** : mêmes passages et mêmes tailles qu'E1-B, mais répartis au hasard ; les auteurs sont alors partagés entre partitions, ce qui est le but de la comparaison.
- **Justification :** empêcher le modèle de reconnaître les auteurs (cahier des charges, § 9) ; comparer E1-A et E1-B à volume égal.
- **Limite :** seuls les doublons exacts sont retirés ; les quasi-doublons (même ḥadīth avec de légères variantes) restent possibles entre auteurs.
- **Résultat (après D12 et D13) :** 200 255 passages construits (146 426 CA, 53 829 MSA), 62 doublons exacts supprimés. Après D14 : 780 passages retirés.

  | Partition | Passages par classe | Auteurs CA | Auteurs MSA |
  |---|---:|---:|---:|
  | Entraînement | 20 202 | 1 523 | 386 |
  | Validation | 4 788 | 326 | 83 |
  | Test | 4 108 | 328 | 82 |

  Les critères de faisabilité du cahier des charges (§ 5.4) sont largement dépassés : 82 auteurs MSA en test pour un minimum de 5.
- **Statut :** proposée.

## D11 — Conventions orthographiques des sources

- **Date :** 02/12/2026
- **Difficulté :** en relisant des passages, on trouve des graphies propres à certaines éditions, par exemple « وفى » (alif maqṣūra à la place du yāʾ final), courante dans les livres égyptiens de la fondation Hindawi (classe MSA).
- **Décision :** pas de normalisation dans la version principale ; ces graphies sont à surveiller dans l'analyse des erreurs et des traits (E6). Si elles ressortent parmi les traits discriminants, une variante normalisée (ى → ي, alif hamzés → ا) sera testée dans E2.
- **Justification :** ne pas effacer de vraies caractéristiques sans preuve qu'elles faussent le modèle (cahier des charges, § 6.5).
- **Résultat (30/12/2026) :** la variante normalisée a été testée (`src/train_classic.py --texte text_norm`). Les scores ne baissent pas (M1 : 0,884 → 0,889 ; M2 : 0,880 → 0,883 ; M5 : 0,885 → 0,888) : l'orthographe n'est pas un raccourci. Dans l'entraînement, « فى » est d'ailleurs plus fréquent en CA (5,3 % des « في / فى ») qu'en MSA (1,3 %). La version principale reste non normalisée.
- **Statut :** proposée.

## D12 — Références bibliographiques restées dans les textes

- **Date :** 02/12/2026
- **Difficulté :** les premiers résultats (version 1, conservés dans `results/*/v1_avant_D12/`) donnent un F1 macro d'environ 0,88 pour M1 et M2. Mais parmi les traits les plus discriminants de M2 pour la classe MSA, on trouve en tête « (مسألة », « ص », « (ج », « (ج ص » et « ه. ». Ce sont les restes de références bibliographiques et de dates (« (ج 3 ص 45) » = tome 3, page 45 ; « (مسألة 12) » ; « 310 هـ. ») une fois les chiffres supprimés par D08. Ces restes sont rares (1 à 3 % des passages) mais plus fréquents en MSA, typiques des ouvrages savants modernes, et le modèle s'en sert.
- **Décision :** retirer les références entières **avant** de supprimer les chiffres : toute parenthèse contenant un chiffre, les formes « ج 3 ص 45 » et « ص 12 », les dates suivies de « هـ », « ه » ou « م ». Les passages, partitions et résultats sont recalculés.
- **Justification :** même raison que D08 : ce sont des conventions d'édition, pas des traits de la langue.
- **Intérêt pour le rapport :** exemple concret de l'importance de l'analyse des traits (E6) : sans elle, le score aurait été accepté tel quel. Les traits CA en tête (« ثنا », « حدثنا », « نا » : formules de transmission des ḥadīth ; « قوله », « فصل ») sont, eux, des traits réels de la langue et des genres classiques.
- **Résultat :** après recalcul, les scores ne changent presque pas (M1 en E1-B : 0,886 avant, 0,884 après). Les références ne faisaient donc pas le score, mais elles faussaient la liste des traits discriminants.
- **Statut :** proposée.

## D13 — Indices restants après D12

- **Date :** 02/12/2026
- **Difficulté :** parmi les 30 traits MSA les plus forts de M2 (E1-B, après D12), plusieurs ne relèvent pas de la variété de langue :
  - restes de références : « ج » seul (tome sans page), « و و » (de « 3 و 4 »), « سنة » (année dont le chiffre a été retiré) ;
  - formule de bénédiction surtout chiite (« صلى الله عليه وآله وسلم ») : « وآله وسلم », « عليه وآله » ; on craignait que le modèle associe ce courant religieux à la MSA ;
  - indices de genre : « ترجمه » (traductions), « اللي » (dialecte dans les romans).
- **Décision :**
  1. **restes de références : retirés.** Avant la suppression des chiffres, on retire aussi « ج » suivi d'un nombre (tome cité sans page) et les intervalles de numéros (« 3 و 4 », « 12-15 »). Même logique que D12. Tout est recalculé.
  2. **formule chiite : gardée et mesurée** (`src/analyse_formule.py`). Résultat (version 3, après D14) : elle figure dans 3,1 % des passages CA et 3,4 % des passages MSA de l'entraînement, donc elle ne peut pas servir de raccourci à elle seule. Les passages qui la contiennent sont en revanche plus difficiles dans les deux classes (M1 : 75 % de bonnes réponses en CA contre 93 % sans formule ; 28 % en MSA contre 86 %), et représentent 81 des 948 erreurs de M1 (8,5 %). Ce sont des textes religieux chiites des deux époques, au style proche ; en MSA, ils ne sont que 54 dans le test, ce qui rend le 28 % fragile. En version 2, avant D14, les chiffres étaient de 3,0 % en MSA, 79 % et 61 % de bonnes réponses, et 85 erreurs sur 1 002 : le changement des auteurs du test a surtout fait baisser le score des passages MSA avec la formule. À présenter dans l'analyse des erreurs comme un sous-ensemble difficile, pas comme un biais.
  3. **« سنة », « ترجمه », « اللي » : gardés** (vrais mots), à discuter dans l'analyse des traits (E6).
- **Résultat :** « ج » disparaît des traits discriminants. « و و » reste parmi eux, mais ne vient plus de références : ce sont des listes de lettres dans quelques dictionnaires (60 passages au total, dont 12 dans un seul ouvrage). Scores quasi inchangés : M1 en E1-B passe de 0,884 à 0,886.
- **Statut :** proposée.

## D14 — Textes anciens repérés à l'annotation des genres

- **Date :** 10/12/2026
- **Difficulté :** en annotant le genre des 1 806 œuvres MSA (fichier d'annotation, préparation de E3), on a trouvé des textes rangés en MSA mais composés surtout de texte ancien, que la règle de D04 n'avait pas repérés (le vrai auteur n'apparaît pas dans les métadonnées) :
  - abrégés ou extraits d'auteurs anciens (al-Dhahabī, Ibn al-Jawzī, Ibn Kathīr, al-Bayhaqī) ;
  - éditions de textes anciens (Ibn ʿAbd Rabbih, Abū Zurʿa al-Rāzī, Ibn Zabāla, fragments d'ouvrages perdus, poésie des Kharijites) ;
  - recueils d'anecdotes recopiées de sources anciennes (série *Nawādir* d'Ibrāhīm Zaydān) ;
  - études modernes contenant de très longues citations anciennes (commentaire du dīwān d'al-Mutanabbī, anthologies de poésie).
- **Vérification :** chaque cas douteux a été tranché en lisant des passages. Les **traductions modernes** de textes anciens (Gilgamesh, chronique de Boukhara, *Safarnāma*, adaptation des *Mille et une nuits*) sont **gardées** en MSA : leur langue est de l'arabe moderne.
- **Décision :** 26 œuvres exclues, listées avec leur motif dans `manifests/exclusions_manuelles.csv`. `src/select_works.py` les marque `texte_ancien_sous_editeur_moderne` ; `src/split_dataset.py` retire leurs passages (780) avant de refaire les partitions. Le fichier des passages n'est pas reconstruit, pour que tous les autres passages restent identiques.
- **Justification :** même raison que D04 : un passage classique étiqueté MSA apprend une erreur au modèle et fausse la note. Sur l'ancien test, M1 classait « CA » 61 des passages de ces textes : ces « erreurs » étaient en fait de bonnes réponses.
- **Résultats avant correction :** archivés dans `results/*/v2_avant_D14/` et `manifests/v2_avant_D14/`.
- **Résultat, comparaison à modèles égaux :** les modèles d'avant D14, évalués sur l'ancien test sans les passages de ces 26 textes : M1 passe de 0,886 à 0,892, M2 de 0,878 à 0,883 ; seul le rappel MSA change (M1 : 85,1 % → 86,2 %).
- **Intérêt pour le rapport :** exemple concret de bruit d'étiquetage dans un corpus étiqueté par la date de l'auteur, et de l'utilité d'une relecture humaine.
- **Statut :** proposée.

## D15 — Test externe sur KSUCCA : contamination

- **Date :** 30/12/2026
- **Difficulté :** KSUCCA (arabe classique jusqu'au IVe siècle H) vient presque entièrement de shamela.ws, comme une grande partie d'OpenITI. Beaucoup de ses livres et de ses auteurs sont donc déjà dans nos données : en reliant les titres et les noms d'auteurs (`metadata.xls` de KSUCCA), environ 60 % des livres (246 sur 410) correspondent à un auteur de l'entraînement E1-B. Cette correspondance est approximative : les noms sont écrits différemment dans les deux corpus, 78 livres ne trouvent aucune correspondance et certains en trouvent plusieurs.
- **Décision :** on ne trie pas par auteur, mais sur le texte lui-même : un passage de KSUCCA est retiré si plus de 20 % de ses 8-grammes de mots apparaissent dans les passages d'entraînement E1-B (344 passages sur 10 479). Les passages sont préparés comme ceux d'OpenITI (même nettoyage, 100 mots, au plus 30 par œuvre et 100 par auteur). KSUCCA ne contient qu'une classe : la mesure est le rappel CA, avec un intervalle à 95 % par bootstrap sur les auteurs. M1 et M2 sont réentraînés sur E1-B avec le C de `results/metrics/E1B.json` (les modèles n'avaient pas été sauvegardés).
- **Justification :** retirer le texte déjà vu évite de mesurer de la mémorisation. Garder les auteurs déjà vus est acceptable, car E1 montre que l'effet de l'auteur est faible (environ un point entre E1-A et E1-B).
- **Conséquence :** KSUCCA n'est pas un test indépendant d'OpenITI. Il montre que le modèle reconnaît le classique dans une autre préparation des textes, pas qu'il le reconnaît dans des textes nouveaux.
- **Statut :** proposée.

## D16 — Test externe MSA : presse Abu El-Khair au lieu d'OSIAN

- **Date :** 30/12/2026
- **Difficulté :** OSIAN, prévu comme test externe MSA, n'est distribué que par le site de Leipzig (Wortschatz), injoignable le 30/12 (le nom `corpora.wortschatz-leipzig.de` n'existe plus, les autres adresses ne répondent pas, depuis le terminal comme depuis un navigateur).
- **Décision :** on le remplace par le corpus de presse **Abu El-Khair** (Abu El-Khair, 2016, arXiv:1611.04033) : 5,2 millions d'articles de 10 journaux de 8 pays (Égypte, Arabie saoudite, Émirats, Liban, Koweït, Algérie, Yémen, Syrie), copie sur Hugging Face (`MohamedRashad/arabic-billion-words`). On n'en lit qu'un échantillon : 200 paquets de 25 articles tirés à des positions au hasard (graine 42), soit 5 000 articles (`src/telecharger_presse.py`). Chaque article donne au plus un passage de 100 mots, préparé comme ceux d'OpenITI, en sautant les 10 premiers mots (lieu, agence, nom du journal) ; au plus 500 passages par journal. L'intervalle à 95 % est calculé en tirant les journaux avec remise. Avec KSUCCA, on calcule aussi le F1 macro sur un ensemble équilibré (autant de passages CA que MSA).
- **Justification :** comme OSIAN, c'est de la presse de plusieurs pays, très différente du catalogue de Hindawi : c'est ce qu'il faut pour savoir si le modèle a appris la MSA ou le style d'un éditeur.
- **Limites :** la licence n'est pas précisée par la copie Hugging Face ; le corpus sert seulement à l'évaluation et n'est pas redistribué (`data/` est exclu de Git). Les articles datent surtout des années 2000. La presse est un genre très éloigné du classique, donc facile.
- **Statut :** proposée.

---

## Points en attente

- Validation par l'équipe des décisions D01 à D16.
- Repérage des quasi-doublons entre auteurs.
