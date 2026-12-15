# volvic : la fiscalité du particulier sur NumWorks

**volvic** est une application Python pour calculatrice **NumWorks**. Elle transforme
toutes les formules « à connaître » du cours *Fiscalité du particulier & loi Madelin*
(Bachelor CCAB, barème 2026 / revenus 2025) en **36 calculateurs interactifs**.
On choisit une formule, on saisit ses valeurs, et l'application calcule puis affiche le
résultat avec ses unités.

| Menu principal | Un résultat (exercice 5, Sophie) |
|---|---|
| ![Menu principal](captures/1_menu_principal.png) | ![F16 : 10 % ou frais réels](captures/4_f16_resultat.png) |

---

## 1. Le fichier à installer

**`volvic.py`** (22 Ko) est le seul fichier à mettre sur la calculatrice. Le reste du
dossier sert à le fabriquer et à le tester :

| Élément | Rôle |
|---|---|
| `volvic.py` | **l'application, prête à installer** |
| `src/` | sources lisibles : moteur de calcul (`base.py`), menus (`menu.py`), une source par catégorie (`c1_foyer.py` … `c8_reductions.py`) |
| `outils/build.py` | assemble `src/` en un seul `volvic.py` |
| `tests/test_volvic.py` | 99 scénarios concrets, rejoués sur ordinateur |
| `tests/simulateur/` | les mêmes 99 scénarios, rejoués sur le logiciel de la calculatrice (simulateur officiel NumWorks) |
| `captures/` | écrans réels de l'application |

---

## 2. Installation sur la calculatrice

Il vous faut la calculatrice, son câble USB, un ordinateur avec **Google Chrome** (ou
Microsoft Edge) et un compte NumWorks gratuit. Firefox et Safari ne savent pas
communiquer avec la calculatrice par USB.

1. **Mettre la calculatrice à jour** (conseillé). Connectez-vous sur
   <https://my.numworks.com>, branchez la calculatrice, puis utilisez la page de mise à
   jour (<https://my.numworks.com/devices/upgrade/>). volvic a été validé sur la
   version 26 du logiciel NumWorks.
2. **Créer le script sur le site.** Dans la section **Mes scripts** de
   <https://my.numworks.com/python>, créez un nouveau script et nommez-le **`volvic.py`**. Ouvrez
   le fichier `volvic.py` sur l'ordinateur, copiez **tout** son contenu (Ctrl+A puis
   Ctrl+C), collez-le dans l'éditeur du site (Ctrl+V) et enregistrez.
3. **L'envoyer.** Branchez la calculatrice allumée en USB, puis, dans **Mes scripts**,
   cliquez sur **Envoyez vers ma calculatrice**.
4. **Vérifier.** Sur la calculatrice, ouvrez l'application **Python** :
   `volvic.py` apparaît dans la liste des scripts.

> Si l'envoi échoue faute de place, supprimez d'anciens scripts. L'espace réservé aux
> scripts est limité : environ 40 Ko au total d'après nos mesures, et volvic en occupe 22.

### Lancer l'application

- Application **Python**, puis flèche droite jusqu'aux `···` à droite de
  `volvic.py`, **OK**, et **Exécuter le script**.
- Ou, plus court : **Console d'exécution**. L'option **Importation auto** du script
  est activée par défaut, donc le menu volvic démarre tout seul à l'ouverture de la
  console. Si cela vous gêne pour d'autres usages de la console, désactivez cette option
  dans les mêmes `···`.
- En dernier recours, dans la console, tapez `from volvic import *` puis EXE.

---

## 3. Utilisation (clavier de la calculatrice)

| Action | Touche(s) |
|---|---|
| Choisir un menu ou une formule | taper son numéro puis **EXE** |
| Revenir en arrière ou quitter | **EXE** sans rien taper, ou la touche **Retour** (flèche ⟲) |
| Répondre oui / non | **1** = oui, **0** = non |
| Saisir un montant | en euros ; virgule avec la touche **.** ; un calcul est accepté (`30000+5000`, `12*215`) |
| Saisir un taux (TMI) | en % : `30` pour 30 % (`0.3` est aussi compris) |
| Après un résultat | **1** puis EXE = refaire le calcul ; **EXE** = retour au menu |

Chaque calculateur affiche d'abord son numéro, son nom et sa formule, puis pose les
questions une par une. Les résultats s'affichent sous la ligne `--- Resultat ---`, et la
conclusion (souvent en MAJUSCULES) est sur les dernières lignes. Une saisie impossible (texte, montant négatif…) affiche
`Valeur invalide` et la question est reposée. La touche Retour, pendant une question,
abandonne le calcul.

L'écran de la calculatrice n'affiche pas les accents ni le symbole €. L'application écrit
donc sans accents et utilise « EUR ».

---

## 4. Les 36 calculateurs

Ils sont classés en 8 catégories. « Diapo » indique la diapositive source du PowerPoint.
★ signale une formule prise sur une diapo sans pictogramme mais nécessaire à un calcul
« à connaître » (barème, barème kilométrique, mémo des chiffres clés…).

### 1. Foyer et parts
| N° | Calculateur | Formule / règle | Diapo |
|---|---|---|---|
| F1 | Nombre de parts | base : seul 1, couple 2, veuf avec enfants 2 ; enfants 1 et 2 : +½, 3e et suivants : +1 ; résidence alternée : moitié ; parent isolé +½ (+¼ si seulement des enfants en alternance) | 18, corrigé 2 |
| F2 | Rattachement enfant majeur | possible si < 21 ans, < 25 ans s'il étudie, ou invalide | 17 |
| F3 | Domicile fiscal (art. 4 B) | résident si 1 critère sur 3 : foyer/séjour principal, activité pro, centre des intérêts économiques | 9 |

### 2. Calcul de l'IR
| N° | Calculateur | Formule / règle | Diapo |
|---|---|---|---|
| F4 | Barème et TMI | QF = RNI ÷ parts ; 0 % ≤ 11 600 ; 11 % ≤ 29 579 ; 30 % ≤ 84 577 ; 41 % ≤ 181 917 ; 45 % au-delà | 22 ★ |
| F5 | IR complet (6 étapes) | RBG → RNI → QF → impôt brut (avec plafonnement) → décote → réductions puis crédits | 23, 26 |
| F6 | Plafonnement du QF | avantage ≤ 1 807 € par demi-part au-delà de 1 part (seul) ou 2 parts (couple) | 54, 63 ★ |
| F7 | Décote | seul : 897 − 45,25 % × impôt ; couple : 1 483 − 45,25 % × impôt | 63 ★ |
| F8 | Seuil de 61 € | impôt < 61 € : non mis en recouvrement | 15 ★ |
| F9 | Réductions puis crédits | impôt − réductions (≥ 0), puis − crédits (excédent remboursé) ; niches ≤ 10 000 € | 23, 56 |

### 3. Salaires et frais
| N° | Calculateur | Formule / règle | Diapo |
|---|---|---|---|
| F10 | Exonérations étudiants | apprenti / stage : 21 622 € ; job étudiant < 26 ans : 5 405 € ; heures sup : 7 500 € | 28, 29 |
| F11 | Déduction 10 % salaires | 10 % du net imposable, min 509 €, max 14 555 € | 32 |
| F12 | Abattement 10 % pensions | 10 % des pensions, plafond 4 439 € par foyer | 32, 63 |
| F13 | Distance annuelle | aller × 2 × jours, aller limité à 40 km | 32 |
| F14 | Barème kilométrique | d ≤ 5 000 : d × a ; 5 001–20 000 : d × b + c ; > 20 000 : d × e ; électrique +20 % | 33 ★ |
| F15 | Frais de repas | (coût du repas − 5,45 €) × nombre de repas | 32 |
| F16 | 10 % ou frais réels | frais réels (km + autres) comparés à la déduction de 10 % : on garde le plus élevé | 32, corrigé 5 |

### 4. TNS et Madelin
| N° | Calculateur | Formule / règle | Diapo |
|---|---|---|---|
| F17 | Micro-entreprise | bénéfice = CA × (1 − abattement) : vente 71 %, services 50 %, BNC 34 %, min 305 € ; versement libératoire 1 / 1,7 / 2,2 % ; seuils 188 700 / 203 100 et 77 700 / 83 600 € | 38 ★ |
| F18 | Madelin / PER TNS | bénéfice imposable = bénéfice − cotisations ; plafond PER = 10 % B + 15 % (B − PASS), min 4 806 €, max 88 911 € (PASS 2026 : 48 060 €) | 53, 62 |

### 5. Placements, plus-values
| N° | Calculateur | Formule / règle | Diapo |
|---|---|---|---|
| F19 | PFU (flat tax) | 12,8 % IR + 18,6 % PS = 31,4 % (17,2 % de PS avant 2026 et pour AV, PEL, CEL) | 41, 43 |
| F20 | Intérêts : PFU ou barème | barème = TMI + 18,6 %, moins 6,8 % × TMI de CSG déductible | 44 |
| F21 | Dividendes : PFU ou barème | barème = TMI sur 60 % (abattement 40 %) + 18,6 % de PS sur le brut, moins la CSG déductible | 44 |
| F22 | Plus-values mobilières | PV = cession − acquisition − moins-values (reportables 10 ans) ; titres achetés avant 2018 : abattement 50 % (2 à 8 ans) ou 65 % (> 8 ans) | 47 ★ |
| F23 | CSG déductible | 6,8 % des revenus imposés au barème ; économie N+1 = CSG déductible × TMI | 44 |

### 6. Revenus fonciers
| N° | Calculateur | Formule / règle | Diapo |
|---|---|---|---|
| F24 | Micro-foncier ou réel | micro (loyers ≤ 15 000 €) : loyers × 70 % ; réel : loyers − charges ; coût = base × (TMI + 17,2 %) | 49 |
| F25 | Déficit foncier | imputable sur le revenu global ≤ 10 700 € (21 400 € rénovation énergétique), hors intérêts ; reste reportable 10 ans ; +20 € de frais par local | 50 |

### 7. Charges déductibles
| N° | Calculateur | Formule / règle | Diapo |
|---|---|---|---|
| F26 | Pension alimentaire | enfant majeur ≤ 6 855 € (forfait 4 075 € s'il est hébergé) ; ex-conjoint ou ascendant sans plafond ; économie = déduction × TMI | 52 |
| F27 | PER salarié | plafond 10 % des revenus N-1 ; 2025 : 4 637 à 37 094 € ; 2026 : 4 710 à 37 680 € ; coût = versement × (1 − TMI) | 53 |
| F28 | Rattachement ou pension | compare les deux impôts : demi-part plafonnée à 1 807 €, −183 € si études supérieures, contre pension déduite | 54 ★ |

### 8. Réductions et crédits
| N° | Calculateur | Formule / règle | Diapo |
|---|---|---|---|
| F29 | Déduction / réduction / crédit | déduction : économie = M × TMI ; réduction : limitée à l'impôt ; crédit : excédent remboursé ; niches ≤ 10 000 € | 56 |
| F30 | Dons | 66 % dans la limite de 20 % du revenu imposable ; 75 % jusqu'à 1 000 € (2 000 € à partir du 14/10/2025) | 57 |
| F31 | Frais de scolarité | collège 61 €, lycée 153 €, supérieur 183 € par enfant | 57 |
| F32 | EHPAD | 25 % des dépenses, retenues ≤ 10 000 € par personne | 57 |
| F33 | Capital de PME | 18 % à 25 % des versements, ≤ 12 000 € (seul) ou 24 000 € (couple) | 57 |
| F34 | Emploi à domicile | crédit 50 %, plafond 12 000 € + 1 500 € par enfant (max 15 000 €) | 58, corrigé 12 |
| F35 | Garde d'enfant < 6 ans | crédit 50 % des frais nets d'aides, ≤ 3 500 € par enfant | 58, corrigé 12 |
| F36 | Cotisations syndicales | crédit 66 % | 58 |

### Compléments et limites

Ces compléments officiels ont été ajoutés parce que le PowerPoint ne les détaille pas.
Ils avaient été validés avec la liste des formules, avant le développement :

- formule de la décote : 897 € (seul) ou 1 483 € (couple) − 45,25 % × impôt brut ;
- plafond de l'emploi à domicile : 12 000 € + 1 500 € par enfant, maximum 15 000 € ;
- plafond du PER TNS : 10 % du bénéfice + 15 % de la part entre 1 et 8 PASS, minimum 10 % du PASS ;
- parent isolé n'ayant que des enfants en résidence alternée : +¼ part.

Ces points ne sont **pas** gérés : les plafonds propres au contrat Madelin, le minimum
de l'abattement de 10 % par pensionné et le plafonnement spécifique de la demi-part du
parent isolé. Les résultats sont pédagogiques et ne remplacent pas le simulateur
officiel d'impots.gouv.fr.

---

## 5. Compatibilité NumWorks (vérifiée)

Tout a été vérifié sur le **simulateur officiel NumWorks, version 26.3**. C'est le
logiciel même de la calculatrice, compilé pour le navigateur.

- **Installation et lancement** par le vrai parcours : liste des scripts, `···`,
  « Exécuter le script ». Le lancement par la « Console d'exécution » a aussi été testé.
- **Clavier** : navigation avec EXE et la touche Retour, saisie des nombres et de calculs
  (`30000+5000`).
- **Les 99 scénarios de test passent sur le firmware**, catégorie par catégorie
  (voir `captures/autotest_firmware.png`).
- **Mémoire.** La calculatrice ne peut pas compiler un gros script d'un seul coup : une
  première version de 24 Ko d'un bloc provoquait une `MemoryError`. volvic ne compile
  donc que le menu au démarrage. Le code de chaque catégorie est stocké sous forme de
  texte et compilé seulement quand on ouvre cette catégorie, puis libéré quand on la quitte.
  Mesures sur le firmware : **29 Ko libres au menu, 25 à 29 Ko libres** dans n'importe
  quelle catégorie. Chaque catégorie se compile encore même quand on retire 12 à 22 Ko
  de mémoire.
- **Écran** : 29 caractères au plus par ligne (30 visibles) et texte sans accents, que
  la console n'affiche pas.
- **Langage** : uniquement le cœur de MicroPython (aucun module importé), sans
  f-strings ni fonctions absentes de la calculatrice (`str.rjust`, `bytearray`…), qui
  ont été testées une par une sur le firmware.

Calculatrices concernées : les NumWorks à jour (logiciel version 26). Les versions plus
anciennes et les firmwares non officiels (Upsilon, Omega…) n'ont pas été testés.

| F5 : IR complet | F9 : réductions puis crédits (corrigé 12) |
|---|---|
| ![F5](captures/5_f5_ir_complet.png) | ![F9](captures/6_f9_remboursement.png) |

---

## 6. Tests sur des exemples concrets

### Sur ordinateur

```bash
python3 volvic/tests/test_volvic.py
```

Ce test exécute le vrai `volvic.py` en simulant le clavier. Il vérifie que le fichier est à
jour avec `src/`, contrôle le moteur (barème, plafonnement, décote, formats), les menus
et la largeur des lignes, puis rejoue **99 scénarios**. Il doit finir par
`99 scenarios, 0 echec(s)`. Quelques exemples, tirés des corrigés du cours :

| Calculateur | Données saisies | Résultat affiché | Source |
|---|---|---|---|
| F1 | Hugo et Clara : couple, 1 enfant + 1 en alternance | 2,75 parts | corrigé 2 |
| F4 | RNI 90 000 €, 3 parts | QF 30 000 €, TMI 30 % | diapo 22 |
| F5 | RNI 90 000 €, couple, 3 parts | impôt brut 9 593,98 € (plafonnement QF), à payer 9 594 € | diapo 22, calcul vérifié à la main |
| F10 | Lucas, apprenti, 23 000 € | imposable 1 378 €, 869 € après 10 % (min 509 €) | corrigé 4 |
| F10 | Emma, job étudiant, 6 200 €, 22 ans | imposable 795 €, 286 € après 10 % | corrigé 4 |
| F16 | Sophie : 34 000 €, 28 km, 215 jours, 5 CV | frais km 5 693,28 € > 3 400 € → frais réels | corrigé 5 |
| F9 | impôt 2 900 €, réductions 1 131 €, crédits 6 500 € | reste 1 769 €, remboursement 4 731 € | corrigé 12 |
| F30 | dons 600 € (aide aux personnes) + 800 € | 450 € + 528 € = 978 € | corrigé 12 |
| F34 | emploi à domicile 9 500 €, 2 enfants | plafond 15 000 €, crédit 4 750 € | corrigé 12 |
| F35 | crèche de Lou, 4 200 € (aides déduites) | base 3 500 €, crédit 1 750 € | exercice et corrigé 12 |
| F27 | PER 1 000 € à TMI 30 % | économie 300 €, coût réel 700 € | diapo 53 |
| F26 | pension de 8 000 € à un enfant majeur, TMI 30 % | déduction 6 855 €, économie 2 056,50 € (≈ 2 057 €) | diapos 52 et 54 |
| F19 | 1 000 € de revenus en 2026 | IR 128 € + PS 186 € = 314 €, net 686 € | diapo 41 |

### Sur le logiciel de la calculatrice

Il faut `node` et `playwright` (Chromium).

```bash
volvic/tests/simulateur/prepare.sh
```

```bash
volvic/tests/simulateur/lancer.sh
```

`prepare.sh` télécharge une fois le simulateur officiel. `lancer.sh` rejoue les
99 scénarios sur le firmware et mesure la mémoire. Il produit une capture par catégorie
dans `tests/simulateur/sortie/captures/`, qui doit afficher `Scenarios OK : n/n`.

---

## 7. Modifier l'application

1. Modifier les sources dans `src/` (une catégorie = un fichier `cN_*.py`, qui se
   termine par la liste `L` de ses calculateurs).
2. Assembler et tester :

```bash
python3 volvic/outils/build.py
```

```bash
python3 volvic/tests/test_volvic.py
```

Le code des catégories est rangé dans `volvic.py` entre `'''` : les fichiers `cN_*.py`
ne doivent contenir ni `'''` ni antislash (`build.py` le vérifie). Les lignes affichées
doivent tenir en 29 caractères, sans accents (le test le vérifie).
