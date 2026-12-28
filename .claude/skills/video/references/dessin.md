# Dessiner un plan soi-même

Quand l'utilisateur n'a pas accepté de génération payante, Iris dessine les plans en SVG et les anime. C'est gratuit, net à toutes les tailles, et un personnage reste identique d'un plan à l'autre. Le style qui marche : la silhouette, comme dans un roman graphique ou un théâtre de papier. Un visage réaliste dessiné ainsi serait raté : on montre un dos, un profil, une main, une ombre.

## Les fichiers

Dans `videos/<épisode>/medias/` :

- `_commun.svg` : les couleurs, les filtres, les personnages et les décors, une seule fois.
- `s1.svg`, `s2.svg`… : un plan par fichier. `<!-- inclure _commun.svg -->` insère le fichier commun. L'épisode suivant d'une série reprend le même : `<!-- inclure ../../<premier épisode>/medias/_commun.svg -->`.

`data-duree="4"` sur le `<svg>` donne un clip de 4 secondes. Sans lui, c'est une image fixe. Prévois 1 seconde de plus que la scène : le montage coupe. `data-ips="15"` donne un rendu papier découpé et se dessine deux fois plus vite.

```bash
python3 .claude/skills/video/studio.py dessiner <épisode> --brouillon
python3 .claude/skills/video/studio.py dessiner <épisode>
```

Le brouillon sort en quelques secondes une planche avec le début, le milieu et la fin de chaque plan, dans `rendus/dessins.png`. Regarde-la avec Read, corrige, recommence. La seconde commande sort les clips que Cut utilise : `medias/s1.mp4`. Elle ne refait que les plans modifiés.

## Un plan complet

```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 1920" data-duree="4" data-ips="15">
<!-- inclure _commun.svg -->
<style>
  .lueur{animation:vaciller 1.9s steps(1) infinite}
  @keyframes vaciller{0%,60%,100%{opacity:1}62%{opacity:.45}66%{opacity:.95}70%{opacity:.6}74%{opacity:1}}
  .souffle{animation:respirer 1.6s ease-in-out infinite alternate;transform-origin:300px 1920px}
  @keyframes respirer{to{transform:scale(1.014)}}
</style>
<rect width="1080" height="1920" fill="#23275e"/>                    <!-- 1. le fond, le plus clair -->
<g filter="url(#papier)"><rect x="560" y="560" width="300" height="640" fill="#171a42"/></g>  <!-- 2. la porte -->
<g class="lueur"><ellipse cx="710" cy="1205" rx="430" ry="150" fill="url(#halo)"/>
  <rect x="562" y="1190" width="296" height="14" fill="#ffe2ad"/></g>  <!-- 3. la lumière qui raconte -->
<g class="souffle" filter="url(#papier)"><use href="#lea-dos" x="20" y="860" width="560" height="1027"/></g>  <!-- 4. le personnage -->
<rect width="1080" height="1920" fill="url(#vignette)"/>
<rect width="1080" height="1920" filter="url(#grain)" opacity=".16"/>
</svg>
```

Et ce que contient `_commun.svg` :

```svg
<defs>
  <radialGradient id="halo"><stop offset="0" stop-color="#ffb547" stop-opacity=".95"/><stop offset=".35" stop-color="#ffb547" stop-opacity=".35"/><stop offset="1" stop-color="#ffb547" stop-opacity="0"/></radialGradient>
  <radialGradient id="vignette" cx=".5" cy=".42" r=".8"><stop offset=".45" stop-color="#05060f" stop-opacity="0"/><stop offset="1" stop-color="#05060f" stop-opacity=".85"/></radialGradient>
  <filter id="papier" x="-20%" y="-20%" width="140%" height="140%"><feDropShadow dx="0" dy="10" stdDeviation="14" flood-color="#05060f" flood-opacity=".65"/></filter>
  <filter id="grain" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".8" numOctaves="2" seed="4"/><feColorMatrix values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 .55 -.18"/></filter>
  <symbol id="lea-dos" viewBox="0 0 600 1100" overflow="visible">
    <path d="M300 330C250 332 214 350 190 384C110 410 52 470 38 560C20 690 10 860 0 1100H600C590 860 580 690 562 560C548 470 490 410 410 384C386 350 350 332 300 330Z" fill="#0a0c1f"/>
    <path d="M300 60C190 60 138 140 140 236C141 300 150 352 176 372C230 398 370 398 424 372C450 352 459 300 460 236C462 140 410 60 300 60Z" fill="#070816"/>
    <path d="M300 60C410 60 462 140 460 236C459 300 450 352 424 372M410 384C490 410 548 470 562 560" fill="none" stroke="#ffb547" stroke-width="5" stroke-linecap="round" opacity=".55"/>
  </symbol>
</defs>
```

## Les silhouettes prêtes

`.claude/skills/video/dessins/silhouettes.svg` contient des corps déjà justes. Copie-le dans `medias/_silhouettes.svg`, inclus-le comme `_commun.svg`, puis pose une silhouette :

```svg
<use href="#femme-dos" x="240" y="700" width="600" height="1100"/>
```

| De dos | De profil | En pied | Détails |
|---|---|---|---|
| `femme-dos`, `homme-dos` | `femme-profil`, `homme-profil` | `femme-debout`, `homme-debout` | `main-telephone`, `oeil`, `porte-entrouverte` |

Les couleurs se règlent sur le `<svg>` du plan : `style="--corps:#0a0c1f;--creux:#151939;--lisere:#ffb547;--ecran:#c9f6ff"`. Le fichier apporte aussi `#halo`, `#lueur`, `#nappe`, `#vignette`, `#papier` et `#grain`. Change la coiffure, le vêtement ou un accessoire pour créer un personnage à toi : deux épisodes ne doivent pas montrer la même personne par accident.

## Ce qui fait un beau plan

1. **Trois à cinq couches, du fond clair au premier plan presque noir.** Une ombre de papier (`papier`) entre deux couches donne la profondeur.
2. **Une seule source de lumière**, visible ou devinée. Elle éclaire le sujet de l'histoire, pas le personnage. Le personnage reçoit seulement un liseré du côté de la lumière.
3. **La lumière ne se cache pas derrière le personnage.** Place-le sur un tiers de l'image, et ce qu'il regarde sur l'autre.
4. **Une silhouette se lit en une seconde.** Remplis-la mentalement de noir : on doit reconnaître la posture. Un signe distinctif par personnage : une coiffure, un col, un chapeau.
5. **De grandes formes simples.** Des courbes (`C`, `Q`) pour les corps et les tissus, des droites pour les murs et les portes. Peu de détails, tous utiles.
6. **La perspective tient avec un point de fuite.** Toutes les lignes du sol et des murs partent de lui, à hauteur des yeux.
7. **L'accent est rare.** La couleur vive n'apparaît que sur ce qui compte.
8. **Varie la taille du plan.** Plan large du décor, dos en plan moyen, gros plan d'un objet : ce sont trois dessins, pas trois recadrages.

## Animer

Une action par plan, et un léger mouvement de vie : une respiration, une lampe qui vacille, de la pluie. Utilise des animations CSS (`@keyframes`) ou SMIL. Un mouvement commence et finit doucement (`ease-in-out`) ; un éclairage saute (`steps(1)`). Cut ajoute le mouvement de caméra : n'en dessine pas.

Pluie, poussière, neige : une dizaine de traits ou de points, avec des délais négatifs pour qu'ils tombent déjà à la première image (`animation-delay:-.7s`).

## Avant de valider

- Sur la planche, reconnaît-on chaque plan en une seconde, sans lire le script ?
- Le haut de l'image est-il calme, pour l'accroche ? Rien d'important sous la moitié basse à droite, ni tout en bas ?
- Un membre détaché du corps, un objet qui flotte, une ombre du mauvais côté ? C'est le défaut le plus courant : vérifie chaque raccord entre deux formes.
- Le personnage est-il exactement le même partout ? Il vient de `_commun.svg`, jamais redessiné.
- Pas de texte dans le dessin : Cut l'ajoute au montage. Un écran de téléphone se montre allumé, sans mots.
