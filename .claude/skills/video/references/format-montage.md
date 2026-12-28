# Le fichier `montage.json`

Un épisode est décrit par un seul fichier, `videos/<épisode>/montage.json`. L'outil le vérifie, le minute et sort le MP4. Une clé mal écrite est toujours refusée, avec une suggestion.

Ce que l'utilisateur veut pour toutes ses vidéos se règle une fois dans `videos/reglages.json`, un fichier privé : `{"duree": [30, 60], "vote": true}`. L'outil refuse alors une vidéo hors de cette durée, ou sans vote à la fin.

## Sommaire

1. Exemple complet
2. Montage
3. Scènes et minutage
4. Textes, images, sous-titres
5. Vote
6. Son
7. Variantes
8. Commandes

## 1. Exemple complet

```json
{
  "titre": "La photo de demain",
  "format": "9:16",
  "charte": "dropmarketing",
  "scenes": [
    {"id": "s1", "source": "medias/s1.png", "paroles": "Il a reçu une photo de lui, prise demain.", "mouvement": "zoom-avant"},
    {"id": "s2", "source": "medias/s2.mp4", "paroles": "Sur la photo, il pleure.", "transition": "glisse-gauche"},
    {"id": "s3", "source": "medias/s3.png", "duree": 1.2, "assombrir": 0.3}
  ],
  "textes": [
    {"id": "accroche", "texte": "Une photo de *demain*", "style": "accroche", "scene": "s1", "position": "haut"}
  ],
  "sous_titres": true,
  "audio": {
    "voix": {"fichier": "audio/voix.mp3"},
    "musique": {"ambiance": "suspense", "envolee": 12.5, "silences": ["s3"]},
    "bruitages": [{"son": "declic", "scene": "s1"}, {"son": "impact", "scene": "s3", "volume": 3}]
  },
  "variantes": {"B": {"textes": {"accroche": {"texte": "Il a vu *son futur*"}}}}
}
```

Les chemins partent du dossier de l'épisode. Un fichier du dépôt s'écrit depuis la racine (`hero.png`). **Un plan d'un autre épisode se reprend tel quel** : `"source": "le-premier/medias/s5.mp4"`. C'est ce qui permet de tenir le rythme d'une série : quelques images neuves, le reste déjà prêt.

## 2. Montage

| Clé | Rôle |
|---|---|
| `titre` | Nom de la vidéo, écrit aussi dans le fichier |
| `format` | `9:16` (défaut), `4:5`, `1:1`, `16:9` |
| `ips` | Images par seconde, 30 par défaut |
| `charte` | Nom d'un fichier de `videos/chartes/` : couleurs, polices, logo, styles |
| `scenes` | Liste des plans, dans l'ordre |
| `textes`, `images` | Éléments posés par-dessus |
| `sous_titres` | `true`, ou un objet de réglages |
| `vote` | Écran de choix A ou B, voir la partie 5 |
| `audio` | Voix, musique, bruitages |
| `variantes` | Versions à comparer |
| `note` | Remarque libre, acceptée partout, jamais affichée |

## 3. Scènes et minutage

La durée d'une scène vient, dans cet ordre :

1. **D'une voix unique pour toute la vidéo** (`audio.voix`, transcrite). Chaque scène porte dans `paroles` les mots dits pendant elle : elle démarre sur son premier mot. Mises bout à bout, les `paroles` redonnent le texte enregistré, dans l'ordre. Un plan sans `paroles` prend sa `duree` sur le silence qui précède la scène suivante.
2. **De la voix propre à la scène** (`voix`) : durée de la prise, plus `avant` et `apres`. Idéal pour les dialogues. Avec une voix unique, la scène se loge dans un de ses silences, ou après sa fin : on allonge un épisode sans rien réenregistrer.
3. **De `duree`**, en secondes.
4. D'une estimation d'après `paroles` (2,6 mots par seconde), utile avant d'avoir la voix. Sinon la vidéo entière, ou 2,5 s pour une image.

| Clé | Rôle |
|---|---|
| `id` | Nom court, repris ailleurs (`scene`, variantes, silences) |
| `source` | Image ou vidéo. Sans source : fond uni ou dégradé |
| `paroles` | Mots dits pendant la scène |
| `voix`, `avant`, `apres` | Enregistrement de la scène, silence avant (0 s) et après (0,25 s) |
| `duree` | Durée voulue |
| `debut` | Point de départ dans la vidéo source |
| `vitesse` | 1 = normale, 0.5 = ralenti, 1.5 = accéléré |
| `cadrage` | `remplir` (plein écran, recadré), `flou` (image entière sur fond flou), `carte` (coins ronds et ombre), `entier` (image entière sur fond uni) |
| `centre` | Point à garder visible, `[x, y]` de 0 à 1. Le visage, en général |
| `largeur`, `position` | Taille et place de l'image pour `carte` et `entier` ; position `haut`, `centre`, `bas` |
| `fond` | Couleur (`#rrggbb` ou nom de la charte) ou dégradé `["#haut", "#bas"]` |
| `assombrir` | 0 à 1, pour détacher un texte |
| `noir` | `true` : l'écran s'éteint exprès pendant cette scène, le contrôle ne le signale pas comme une panne |
| `zoom` | Cadre plus serré dès la première image, autour de `centre` : 1.4 agrandit de 40 %. Pour couper un plan long en deux grosseurs |
| `mouvement` | `fixe`, `zoom-avant`, `zoom-arriere`, `pan-gauche`, `pan-droite`, `pan-haut`, `pan-bas` |
| `intensite` | Force du mouvement : 0.1 agrandit de 10 % |
| `luminosite`, `contraste`, `saturation` | 1 = inchangé. Sert à raccorder deux plans |
| `transition` | Entrée de la scène : `coupe` (défaut), `fondu`, `glisse-gauche`, `glisse-droite`, `glisse-haut`, `glisse-bas`, `zoom`, `flash` |
| `duree_transition` | En secondes |
| `garder_son` | Pour une vidéo : `voix` (parole, sous-titrée si elle est transcrite) ou `ambiance` (fond discret) |
| `volume` | Décibels en plus ou en moins pour ce son |

## 4. Textes, images, sous-titres

Un élément s'affiche pendant une `scene` (avec `decalage` et `duree` en option), ou de `debut` à `fin` en secondes. Sans rien, il reste toute la vidéo.

**Textes**

| Clé | Rôle |
|---|---|
| `texte` | Le mot entre étoiles prend la couleur d'accent : `Une photo de *demain*` |
| `style` | Voir la liste ci-dessous |
| `position` | `haut`, `centre`, `bas` : toujours dans la zone visible |
| `sous` | Id d'un autre élément : se place juste dessous |
| `x`, `y` | Place précise du centre, de 0 à 1 |
| `largeur` | Largeur maximale, de 0 à 1 |
| `alignement` | `gauche`, `centre`, `droite` |
| `rotation` | Degrés |
| `taille`, `couleur`, `accent`, `fond` | Retouches du style. `"fond": false` retire l'étiquette |
| `animation` | `pop` (défaut), `fondu`, `glisse-haut`, `glisse-bas`, `glisse-gauche`, `glisse-droite`, `machine`, `aucune` |
| `sortie` | `aucune` (défaut) ou `fondu` |

Styles : `accroche` (gros, contour, lisible sur tout), `titre` (sombre, sur fond clair), `titre-clair` (blanc, sur image sombre), `texte`, `etiquette`, `bulle` (fond blanc par ligne), `cta` (bouton), `prix`, `mention` (petit), `sous-titres`.

**Images** : `fichier`, ou `logo` à `true` pour celui de la charte. Mêmes clés de place et de temps, plus `opacite`, `rayon` (coins ronds) et `ombre`.

**Sous-titres** : `true` suffit. Ils suivent la voix mot à mot.

| Clé | Rôle |
|---|---|
| `mots` | `"auto"`, ou un fichier de mots minutés |
| `position`, `y` | `bas` par défaut, au-dessus de la légende |
| `taille`, `couleur`, `accent`, `majuscules` | Apparence |
| `mots_par_ecran` | 3 par défaut |
| `surlignage` | `couleur` (défaut), `boite`, `aucun` |
| `masquer` | Scènes ou textes pendant lesquels ils se taisent : `["accroche"]`, quand l'accroche écrite dit déjà la même chose que la voix |

## 5. Vote

Un écran prêt à l'emploi, le même à chaque épisode : la question, deux cartes A et B, la consigne et une barre de temps qui se vide. Il se place seul dans la zone visible, et les sous-titres se taisent pendant qu'il s'affiche.

```json
"vote": {"scene": "vote", "question": "Que doit faire *Lucie* ?", "a": "Remettre le manteau", "b": "Le brûler"}
```

| Clé | Rôle |
|---|---|
| `scene`, `decalage`, `duree` | Quand il s'affiche. Compter 5 à 7 secondes |
| `question` | 40 signes au plus. Le mot entre étoiles prend la couleur d'accent |
| `a`, `b` | Les deux choix, 30 signes au plus chacun. Aussi tentants l'un que l'autre : rien ne doit montrer le bon |
| `image_a`, `image_b` | Deux images carrées, facultatives : les cartes se mettent côte à côte, l'image en haut. On choisit d'un coup d'œil |
| `consigne` | « Écris A ou B en commentaire » par défaut, `""` pour la retirer |
| `apparitions` | Secondes d'arrivée de la question, de A et de B : `[0, 0.5, 0.9]`. À caler sur la voix |
| `haut` | Le vote commence plus bas : 0.26 laisse le premier quart de l'écran à un visage |
| `barre` | `false` retire la barre de temps |
| `choisi` | `"a"` ou `"b"` : montre le résultat du vote précédent. L'autre carte s'efface |

Pour rappeler le dernier vote au début et en lancer un nouveau à la fin, `vote` devient une liste, avec un `id` pour chacun :

```json
"vote": [
  {"id": "rappel", "scene": "s1", "question": "Vous avez choisi", "choisi": "a", "a": "Remettre le manteau", "b": "Le brûler"},
  {"id": "vote", "scene": "vote", "question": "Et maintenant ?", "a": "Fouiller les poches", "b": "Appeler le numéro"}
]
```

L'apparence se règle dans la charte, avec les styles `vote-question`, `vote-choix` et `vote-consigne`.

## 6. Son

L'objet `audio` contient `voix`, `musique` et `bruitages`, tous facultatifs.

**Voix** (`audio.voix`, un objet ou une liste) : `fichier`, `debut` en secondes, `volume`. La lancer dans `transcrire` avant le montage.

**Musique** (`audio.musique`)

| Clé | Rôle |
|---|---|
| `ambiance` | Fabriquée, libre de droits : `energique`, `inspirant`, `chill`, `suspense` |
| `envolee` | Seconde où le rythme entre, à caler sur la bascule de l'histoire |
| `fichier`, `depart` | Un morceau à soi, et la seconde où le prendre. Licence à vérifier |
| `niveau` | Volume par rapport à la voix : -8 dB par défaut |
| `attenuation` | Baisse supplémentaire quand on parle : 9 dB par défaut |
| `silences` | Scènes ou passages `[début, fin]` où la musique se coupe net |

**Bruitages** (`audio.bruitages`) : `son` (fabriqué) ou `fichier`, posé à la seconde `a`, ou au début d'une `scene` plus `decalage` (négatif possible). `duree` et `volume` en option.

Sons fabriqués : `whoosh`, `pop`, `clic`, `ding`, `notification`, `vibreur`, `caisse`, `montee`, `impact`, `battement`, `grondement`, `tic-tac`, `toc-toc`, `declic`, `glitch`, `pluie`, `vent`.

## 7. Variantes

Une variante ne décrit que ce qui change. Une liste se retouche par id, et `null` supprime l'élément :

```json
"variantes": {
  "B": {"textes": {"accroche": {"texte": "Autre accroche"}}},
  "sans-musique": {"audio": {"musique": {"niveau": -60}}}
}
```

Ne changer qu'une chose par variante, sinon le test n'apprend rien.

Pour un vote, la variante sert aussi à préparer les deux suites d'avance : `{"vote": {"rappel": {"choisi": "b"}}, "scenes": {…}}`.

## 8. Commandes

Toutes commencent par `python3 .claude/skills/video/studio.py`.

| Commande | Effet |
|---|---|
| `nouveau <épisode>` | Crée le dossier |
| `verifier <épisode>` | Minutage et contrôle, sans rendu |
| `apercu <épisode>` | Planche de toutes les scènes. `--a 3.2` : une image. `--zones` : ce que l'application cache |
| `rendre <épisode>` | MP4 final, sous-titres `.srt`, planche, contrôle, copie légère et couverture pour le bureau. `--brouillon`, `--variante B`, `--toutes`, `--format 1:1` |
| `transcrire <voix> --texte "…"` | Minute chaque mot, gratuitement, sur la machine, et signale ceux qui sonnent autrement que le script |
| `parler "…" --sortie <fichier>` | Une voix française gratuite, fabriquée sur la machine et déjà minutée. Moins naturelle qu'une vraie : pour minuter un épisode avant de payer, ou quand le quota est épuisé |
| `analyser <vidéo>` | Plans, silences et planche d'un rush |
| `coupes <vidéo>` | Retire silences et hésitations, sort des scènes prêtes à coller |
| `dessiner <épisode>` | Dessine et anime les plans SVG de `medias/`, sans crédits (voir [dessin.md](dessin.md)) |
| `sauvegarde <épisode>`, `restaurer <épisode>` | Copie privée dans le bureau (voir [bureau.md](bureau.md)) |
| `sons` | Liste les sons. `sons suspense --duree 30 --envolee 12` en fabrique un |
| `controler <vidéo>` | Contrôle n'importe quel MP4 |
| `statistiques <épisode>` | Compare l'épisode aux autres vidéos du compte |
| `diagnostic` | Outils installés |
