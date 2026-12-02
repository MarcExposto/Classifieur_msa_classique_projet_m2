# Audit des métadonnées OpenITI

Version : OpenITI Primary Version 2025.1.9 (Zenodo, publiée le 12/02/2026), fichier `OpenITI_metadata_2025-1-9_pri.tsv`.
Filtre : textes en arabe (`language = ara`), une version principale par œuvre.
Script : `src/audit_corpus.py`.

## Volume par classe

| Classe | Règle | Auteurs | Œuvres | Mots | Part des 10 plus gros auteurs |
|---|---|---:|---:|---:|---:|
| CA | mort avant 1200 H | 2 434 | 6 083 | 746 M | 13 % |
| Transition | 1200 à 1350 H | 329 | 769 | 122 M | 37 % |
| MSA | mort après 1350 H | 610 | 1 903 | 210 M | 23 % |
| Indéterminé | pas de date | 8 | 2 | 0,04 M | — |

## Points relevés

- **Assez de données MSA.** 610 auteurs, bien au-delà de la cible de 100 auteurs par classe : le scénario A (OpenITI seul) est faisable.
- **1450 H est une date conventionnelle.** 258 auteurs MSA (69 M de mots) ont la date 1450, qui correspond aux auteurs vivants ou non datés. Parmi eux figurent des entrées qui ne sont pas des auteurs : `MultipleAuthors`, `Multiple`, `Anonymous`, `AnonymousTranslator`, des institutions (`DarIftaMisriyya`, `LajnaDaima`, `JamicaIslamiyya`) et des sites web (`MawqicIslam`). Ces entrées doivent être exclues ou traitées comme des groupes, sinon le découpage par auteur est faussé.
- **Indéterminé** : il s'agit uniquement de manuscrits (`MS…`), à exclure.
- **Diversité de la classe MSA.** Les plus gros auteurs sont des savants religieux (Rashid Rida, Ibn Baz, Ibn ʿUthaymin) et des savants chiites (Agha Buzurg Tihrani, Makarim Shirazi, al-Khuʾi), qui écrivent souvent dans un registre proche du classique. On y trouve aussi des auteurs littéraires modernes (al-ʿAqqad, Zaki Najib Mahmud, Sonallah Ibrahim) : la littérature peut servir de genre commun aux deux classes.
- **Concentration.** Les 10 plus gros auteurs font 23 % des mots MSA : le plafond de passages par auteur est nécessaire.
- **Seuil plus tardif possible.** 434 auteurs MSA ont une date de 1380 H ou plus : l'analyse de sensibilité avec un seuil MSA à 1380 H est faisable.
- **OCR non corrigé** : 463 versions CA et 14 MSA, à exclure.

## Textes classiques rangés sous un nom moderne

Dans OpenITI, l'identifiant d'un texte porte parfois le nom de l'éditeur ou du commentateur moderne, alors que le champ `author_ar` désigne l'auteur classique. Exemples : `1450CabdKarimKhudayr.SharhBulughMaram` (texte d'Ibn Hajar, mort en 852 H), `1420MuhammadNasirDinAlbani.SahihAdabMufrad` (al-Bukhari), `1377AhmadMuhammadShakir.BacithHathith` (Ibn Kathir). Étiquetés par la date de l'identifiant, ces textes seraient comptés MSA.

Règle retenue (`src/select_works.py`) : un texte MSA est exclu si `author_ar` mentionne un décès avant 1200 H, contient « مجهول » (inconnu), ou nomme un auteur classique connu (Ibn Taymiyya, Ahmad ibn Hanbal, al-Bukhari, Ibn Hajar, Ibn al-Sikkit, Ibn Kathir).

Les traductions modernes (par exemple de la fondation Hindawi) sont gardées en MSA : leur langue est bien de la MSA, mais leur style de traduction est une limite à signaler.

## Corpus après sélection

| Classe | Auteurs | Œuvres | Mots |
|---|---:|---:|---:|
| CA | 2 240 | 5 620 | 706 M |
| MSA | 566 | 1 806 | 176 M |

Exclusions : transition (761 versions), OCR non corrigé (485), manuscrits (48), auteurs collectifs ou institutions (42), textes classiques sous un nom moderne (41). Liste complète dans `manifests/works.csv`.

## Décision proposée

Scénario A : corpus principal tiré d'OpenITI seul, après exclusion des manuscrits, des textes OCR non corrigés et des auteurs collectifs, anonymes ou institutionnels. À valider par l'équipe.
