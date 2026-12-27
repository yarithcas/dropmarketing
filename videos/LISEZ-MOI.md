# Mode d'emploi de l'équipe

Parle normalement à Claude dans ce projet. Quelques exemples :

| Tu écris | Ce qui se passe |
|---|---|
| « Fais-moi un épisode sur une fille qui reçoit des messages de son futur » | Toute l'équipe travaille, et tu reçois la vidéo |
| « Plume, trouve une accroche plus forte » | Plume réécrit, Cut remonte |
| « Vigie, qu'est-ce qui marche cette semaine ? » | Une veille avec sources et 3 idées |
| « Voici mes stats : … » | Viral fait le bilan et propose un seul changement |
| « Atlas, on fait le point » | Stratégie, notes de l'équipe, décisions à valider |
| « Applique les décisions du bureau » | Chaque décision validée part chez son responsable |

La commande `/video` fait la même chose.

## Le bureau

C'est une page privée : demande « ouvre le bureau » à Claude pour avoir le lien, ou retrouve-la dans tes artefacts sous le nom « Bureau de l'équipe vidéo ». Tu y vois chaque agent à son poste et tu y regardes les vidéos. Lance une réunion en choisissant un sujet, et appuie sur le bouton rouge « Actionnaire » pour couper la discussion et prendre la parole. À la fin, valide ou refuse chaque décision.

## Où sont les fichiers

Ce dépôt est public. Seuls les agents et leur outil y sont. Tes vidéos, ta stratégie et tes chiffres restent dans ton bureau privé, et Claude les remet ici au début de chaque session.

| Fichier | Contenu |
|---|---|
| `memo.md` | Ton objectif, la stratégie, tes préférences |
| `veille/`, `strategie/` | Les rapports de Vigie et d'Atlas |
| `<épisode>/1-script.md` à `6-bilan.md` | Le travail de chaque agent, dans l'ordre |
| `<épisode>/montage.json` | Le montage, modifiable |
| `<épisode>/rendus/` | Les vidéos |
| `statistiques.csv` | Tes chiffres, une ligne par vidéo |
