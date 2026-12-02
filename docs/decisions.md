# Journal des difficultés et des décisions

Chaque entrée : la difficulté rencontrée, la décision prise, sa justification et son statut.
Statuts : **proposée** (à valider par l'équipe), **validée**, **abandonnée**.

---

## D01 — Source du corpus d'entraînement

- **Date :** 02/12/2026
- **Difficulté :** la présentation (slide 18) prévoyait OpenITI et KSUCCA pour le classique, la presse et Wikipédia pour la MSA. Deux sources différentes par classe permettent au modèle de reconnaître la source (format, ponctuation, conventions de numérisation) et le thème (religieux contre journalistique) au lieu de la variété de langue.
- **Décision :** les deux classes viennent d'OpenITI. KSUCCA et OSIAN servent uniquement de tests externes (E4).
- **Justification :** une seule source limite les biais de provenance et de thème ; l'audit montre assez de textes MSA (566 auteurs après sélection).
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

---

## Points en attente

- Validation par l'équipe des décisions D01 à D06.
- Nettoyage des textes : balises OpenITI, notes et introductions d'éditeurs (à documenter après inspection des fichiers).
