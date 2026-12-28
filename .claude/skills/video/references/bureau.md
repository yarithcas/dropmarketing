# Le bureau

Une page privée, à l'utilisateur seul. Il y voit les sept agents, regarde les vidéos, convoque des réunions et valide des décisions. C'est aussi le coffre de l'équipe : tout ce que git ne garde pas y est copié.

## Sommaire

1. Ouvrir le bureau
2. Restaurer et sauvegarder
3. Montrer l'équipe au travail
4. Montrer un travail ou une vidéo
5. Les réunions et les décisions
6. Recréer la page

## 1. Ouvrir le bureau

Charge les outils avec ToolSearch : `select:mcp__claude-artifacts__list_artifacts,mcp__claude-artifacts__db_get,mcp__claude-artifacts__db_list,mcp__claude-artifacts__db_write,mcp__claude-artifacts__db_write_files,mcp__claude-artifacts__upload_asset`.

Son identifiant (`slug`) et son adresse sont dans `videos/bureau.json`. Si le fichier n'existe pas, cherche la page avec `list_artifacts`, `query` à « Bureau de l'équipe vidéo » : prends celle dont `rel` vaut `mine`, et écris `{"slug": "…", "url": "…"}` dans ce fichier. Elle n'existe pas du tout ? Voir la partie 6.

Une écriture à la fois. Un document qui existe déjà demande son numéro de version (`ifVersion`) : `db_get`, `db_list` et la dernière écriture le donnent.

## 2. Restaurer et sauvegarder

`<quoi>` est le nom d'un épisode, ou `equipe` pour le mémo, les statistiques, les veilles, les stratégies et les chartes.

1. `db_list`, `collection` à `dossier/<quoi>/fichiers`, `as_file` à `true`. Le résultat est un fichier : ne l'ouvre pas, passe son chemin à l'outil. Collection vide, donc pas de fichier : lance la commande sans lui.
2. Pour remettre les fichiers ici : `python3 .claude/skills/video/studio.py restaurer <quoi> <fichier>`
3. Pour copier les fichiers vers le bureau : `python3 .claude/skills/video/studio.py sauvegarde <quoi> <fichier>`, puis passe ce qu'elle affiche aux outils qu'elle nomme.

Un travail récent n'est jamais écrasé, ni ici ni là-bas : l'outil signale les désaccords. Les plans dessinés ne sont pas copiés, seulement leur SVG : `dessiner` les refait. Les rushes de l'utilisateur restent chez lui.

## 3. Montrer l'équipe au travail

```json
{"op": "merge", "path": "bureau/etat", "ifVersion": 7,
 "data": {"agents": {"plume": {"etat": "travail", "tache": "Écrit le script de l'épisode 1", "maj": "2026-12-27T21:30:00Z"}}}}
```

- Agents : `vigie`, `plume`, `iris`, `echo`, `cut`, `viral`, `atlas`.
- `etat` : `travail`, `attente`, `termine` ou `repos`. Un `travail` de plus de 3 heures s'affiche comme terminé.
- `tache` : 5 mots environ. « Écrit le script de l'épisode 1 ».
- `maj` : heure UTC.

`merge` ne touche que les champs envoyés. Deux agents lancés ensemble vont dans la même écriture.

## 4. Montrer un travail ou une vidéo

```bash
python3 .claude/skills/video/studio.py travail videos/ep1/1-script.md --titre "Script : la photo de demain" --resume "Six scènes, 38 secondes, trois accroches au choix."
```

La commande affiche ce qu'il faut passer à `db_write_files`. Le texte complet de l'agent part avec : l'équipe le relit pendant les réunions. Ajoute `--version` si le document existe déjà.

Pour une vidéo, envoie d'abord avec `upload_asset` les deux fichiers que `rendre` a préparés, `…-bureau.mp4` et `…-couverture.jpg`. Puis `travail videos/ep1/4-montage.md` avec `--video` et `--affiche` suivis de leurs `opaque_id`. L'utilisateur la regarde sur la page et peut ouvrir une réunion dessus.

## 5. Les réunions et les décisions

**Demander une réunion** : `merge` sur `bureau/etat` avec `{"reunion": {"sujet": "Faut-il montrer le visage de l'inconnu ?", "par": "atlas"}}`. Quand elle a eu lieu, retire le champ : `{"reunion": {"__delete__": true}}`.

**Lire ce que l'actionnaire a décidé** : `db_list` sur `reunions`. Dans chaque réunion :

- `messages` avec `qui` à `vous` : ses mots exacts. Ils passent avant l'avis des agents.
- `decisions` : `{texte, responsable, statut, appliquee}`. Seules celles dont le `statut` est `validee`, sans `appliquee`, sont à faire. Une décision `refusee` ne revient pas sous une autre forme.

Une fois la décision appliquée, réécris le tableau `decisions` entier avec `"appliquee": true` sur la bonne ligne : un tableau ne se modifie pas par morceaux.

**Lire le cap** : `db_get` sur `bureau/cap` donne ses cinq réponses à Atlas, `objectif`, `public`, `moyens`, `comptes`, `stats`. Recopie-les dans `videos/memo.md`.

Une décision validée n'autorise que ce qu'elle dit : les accords pour dépenser ou pour changer un agent restent ceux du skill.

## 6. Recréer la page

1. `publish_files` avec `.claude/skills/video/bureau/index.html` servi comme `index.html`, titre « Bureau de l'équipe vidéo », icône `office`.
2. `declare_capabilities` : `{"db": {}, "sample": {}, "dictation": {}, "assets": {}, "ui": {"claims": "all"}}`.
3. Écris `bureau/etat` avec les sept agents, puis `slug` et `url` dans `videos/bureau.json`.

Après une modification du fichier de la page, envoie-le de nouveau avec le même `slug` : les données restent. La page naît privée. Ne propose jamais de la partager sans rappeler ce qu'elle contient.
