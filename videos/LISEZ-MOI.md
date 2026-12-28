# Mode d'emploi de l'équipe

Parle normalement à Claude dans ce projet. Quelques exemples :

| Tu écris | Ce qui se passe |
|---|---|
| « Fais-moi un épisode sur une fille qui reçoit des messages de son futur » | Toute l'équipe travaille, et tu reçois la vidéo |
| « Plume, trouve une accroche plus forte » | Plume réécrit, Cut remonte |
| « Vigie, qu'est-ce qui marche cette semaine ? » | Une veille avec sources et 3 idées |
| « Carl, prépare mes comptes » | Noms, bio, photo et guide d'ouverture pour TikTok et Instagram |
| « Carl, publie l'épisode vendredi à 19 h » | Il vérifie tout, te montre, attend ton oui, puis donne le lien |
| « Voici mes stats : … » | Viral fait le bilan et propose un seul changement |
| « Atlas, on fait le point » | Stratégie, notes de l'équipe, décisions à valider |
| « Qu'en pense l'équipe ? » | Les agents proposent, se corrigent et votent, puis Atlas tranche |
| « Applique les décisions du bureau » | Chaque décision prise part chez son responsable |

La commande `/video` fait la même chose.

## Le bureau

C'est une page privée : demande « ouvre le bureau » à Claude pour avoir le lien, ou retrouve-la dans tes artefacts sous le nom « Bureau de l'équipe vidéo ». Tu te promènes dans un bureau en 3D : chaque agent a sa pièce, tu les vois travailler, se lever et aller se parler. Clique sur un agent pour lui parler.

Le bouton rouge « Actionnaire » ouvre une réunion. Les agents proposent, se corrigent et votent, puis Atlas tranche. Appuie de nouveau dessus pour couper la discussion et prendre la parole. Tu peux annuler une décision d'Atlas. Celles qui touchent l'argent, les comptes, une publication, la stratégie ou un agent attendent toujours ton oui.

## Où sont les fichiers

Ce dépôt est public. Seuls les agents et leur outil y sont. Tes vidéos, ta stratégie et tes chiffres restent dans ton bureau privé, et Claude les remet ici au début de chaque session.

| Fichier | Contenu |
|---|---|
| `memo.md` | Ton objectif, la stratégie, tes préférences |
| `reglages.json` | La durée permise et le vote final. L'outil refuse une vidéo qui n'y répond pas |
| `veille/`, `strategie/` | Les rapports de Vigie et d'Atlas |
| `comptes.md` | Tes comptes et le calendrier de publication, tenus par Carl. Aucun mot de passe |
| `<épisode>/1-script.md` à `7-lancement.md` | Le travail de chaque agent, dans l'ordre |
| `<épisode>/echanges.md` | Ce que les agents se sont dit |
| `<épisode>/montage.json` | Le montage, modifiable |
| `<épisode>/rendus/` | Les vidéos |
| `statistiques.csv` | Tes chiffres, une ligne par vidéo |

## Donner Chrome aux agents

Pour qu'ils puissent travailler dans CapCut ou TikTok Studio avec tes comptes, lance l'équipe **depuis ton ordinateur** :

1. Installe l'extension « Claude in Chrome » et connecte-la à ton compte Claude.
2. Ouvre ce projet avec `claude --chrome` dans un terminal, ou dans VS Code avec l'extension Claude Code.
3. Tape `/chrome` et choisis « Enabled by default ».

Ils ne tapent jamais tes mots de passe et ne publient rien sans ton oui.
