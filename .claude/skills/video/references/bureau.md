# Le bureau

Une page privée, à l'utilisateur seul : un bureau en 3D où il voit les huit agents travailler, marcher et se parler, regarde les vidéos, convoque des réunions et décide. C'est aussi le coffre de l'équipe : tout ce que git ne garde pas y est copié.

## Sommaire

1. Ouvrir le bureau
2. Restaurer et sauvegarder
3. Montrer l'équipe au travail
4. Montrer un travail ou une vidéo
5. Montrer les échanges
6. Montrer un conseil
7. Les réunions et les décisions de l'utilisateur
8. Recréer la page

## 1. Ouvrir le bureau

Charge les outils avec ToolSearch : `select:mcp__claude-artifacts__list_artifacts,mcp__claude-artifacts__db_get,mcp__claude-artifacts__db_list,mcp__claude-artifacts__db_write,mcp__claude-artifacts__db_write_files,mcp__claude-artifacts__upload_asset`.

Son identifiant (`slug`) et son adresse sont dans `videos/bureau.json`. Si le fichier n'existe pas, cherche la page avec `list_artifacts`, `query` à « Bureau de l'équipe vidéo » : prends celle dont `rel` vaut `mine`, et écris `{"slug": "…", "url": "…"}` dans ce fichier. Elle n'existe pas du tout ? Voir la partie 8.

Une écriture à la fois. Un document qui existe déjà demande son numéro de version (`ifVersion`) : `db_get`, `db_list` et la dernière écriture le donnent.

## 2. Restaurer et sauvegarder

`<quoi>` est le nom d'un épisode, ou `equipe` pour le mémo, les comptes, les statistiques, les veilles, les stratégies et les chartes.

1. `db_list`, `collection` à `dossier/<quoi>/fichiers`, `as_file` à `true`. Le résultat est un fichier : ne l'ouvre pas, passe son chemin à l'outil. Collection vide, donc pas de fichier : lance la commande sans lui.
2. Pour remettre les fichiers ici : `python3 .claude/skills/video/studio.py restaurer <quoi> <fichier>`
3. Pour copier les fichiers vers le bureau : `python3 .claude/skills/video/studio.py sauvegarde <quoi> <fichier>`, puis passe ce qu'elle affiche aux outils qu'elle nomme.

Un travail récent n'est jamais écrasé, ni ici ni là-bas : l'outil signale les désaccords. Les plans dessinés ne sont pas copiés, seulement leur SVG : `dessiner` les refait. Les rushes de l'utilisateur restent chez lui.

## 3. Montrer l'équipe au travail

```json
{"op": "merge", "path": "bureau/etat", "ifVersion": 7,
 "data": {"agents": {"plume": {"etat": "travail", "tache": "Écrit le script de l'épisode 1", "maj": "2026-12-27T21:30:00Z"}}}}
```

- Agents : `vigie`, `plume`, `iris`, `echo`, `cut`, `viral`, `carl`, `atlas`.
- `etat` : `travail`, `attente`, `termine` ou `repos`. Un `travail` de plus de 3 heures s'affiche comme terminé.
- `tache` : 5 mots environ. « Écrit le script de l'épisode 1 ».
- `maj` : l'heure UTC réelle (`date -u +%FT%TZ`), jamais une heure à venir.

`merge` ne touche que les champs envoyés. Deux agents lancés ensemble vont dans la même écriture.

## 4. Montrer un travail ou une vidéo

```bash
python3 .claude/skills/video/studio.py travail videos/ep1/1-script.md --titre "Script : la photo de demain" --resume "Six scènes, 38 secondes, trois accroches au choix."
```

La commande affiche ce qu'il faut passer à `db_write_files`. Le texte complet de l'agent part avec : l'équipe le relit pendant les réunions. Ajoute `--version` si le document existe déjà. Dans la page, l'agent se lève et va porter son travail au suivant.

Pour une vidéo, envoie d'abord avec `upload_asset` les deux fichiers que `rendre` a préparés, `…-bureau.mp4` et `…-couverture.jpg`. Puis `travail videos/ep1/4-montage.md` avec `--video` et `--affiche` suivis de leurs `opaque_id`. Pour des plans ou une charte, une seule image suffit : `--affiche` sans `--video` la montre en haut de la fiche. L'utilisateur la regarde sur la page et peut ouvrir une réunion dessus.

## 5. Montrer les échanges

1. `python3 .claude/skills/video/studio.py echanges <épisode>` affiche les messages sans réponse, puis la liste à passer à `db_write_files`.
2. Une fois l'écriture réussie : `echanges <épisode> --envoyes`. Un message ne part qu'une fois.

Les agents vont se parler dans la page, et l'onglet « Discussions » garde tout.

## 6. Montrer un conseil

Écris ce que les agents ont vraiment rendu dans un fichier JSON, par exemple `videos/<épisode>/conseil.json`, puis lance `python3 .claude/skills/video/studio.py conseil <fichier>`. La commande compte les voix et affiche la ligne à passer à `db_write_files`.

```json
{
  "sujet": "Que corriger dans le premier montage ?",
  "propositions": [
    {"auteur": "viral", "titre": "Montrer le manteau dès la première image", "texte": "On décide de rester en une seconde. Risque : trop en dire."},
    {"auteur": "plume", "titre": "Couper la scène 4", "texte": "Elle répète la 2. Risque : perdre l'attente."}
  ],
  "corrections": [
    {"de": "iris", "sur": "A", "texte": "D'accord, mais de dos, pour ne pas vendre la fin.", "titre": "Le manteau de dos dès la première image"}
  ],
  "votes": {"viral": "A", "plume": "B", "iris": "A"},
  "choix": "A",
  "verdict": "La A. Elle agit sur la première seconde, là où l'on perd le plus de monde. Plume garde sa scène 4 pour l'attente.",
  "decisions": [{"texte": "Refaire le plan 1 avec le manteau de dos", "responsable": "iris"}]
}
```

- Les propositions prennent les lettres A, B, C dans l'ordre.
- `titre` dans une correction : seulement si elle change la proposition.
- Atlas ne vote pas. S'il choisit contre la majorité, son `verdict` dit pourquoi.
- `statut` d'une décision : rien pour une décision d'Atlas qui s'applique tout de suite, `"a_valider"` si elle attend l'utilisateur.

## 7. Les réunions et les décisions de l'utilisateur

**Demander une réunion** : `merge` sur `bureau/etat` avec `{"reunion": {"sujet": "Faut-il montrer le visage de l'inconnu ?", "par": "atlas"}}`. La page retire la demande quand l'utilisateur ouvre la réunion.

**Lire ce qu'il a décidé** : `db_list` sur `reunions`. Dans chaque réunion :

- `messages` avec `qui` à `vous` : ses mots exacts. Ils passent avant l'avis des agents.
- `propositions`, `votes`, `choix` : les idées, les voix, l'idée retenue par Atlas.
- `decisions` : `{texte, responsable, statut, appliquee}`.

| `statut` | Sens | À faire |
|---|---|---|
| `adoptee` | Atlas a tranché | Oui, sauf si `appliquee` |
| `validee` | L'utilisateur a dit oui | Oui, sauf si `appliquee` |
| `a_valider` | Attend son oui | Non |
| `refusee` | L'utilisateur a dit non | Jamais, même sous une autre forme |

**C'est toi qui relèves ses réponses, jamais lui qui les transmet.** Lis `reunions` au début de chaque tour de travail sur l'équipe et avant chaque livraison, puis applique.

Une fois la décision appliquée, réécris le tableau `decisions` entier avec `"appliquee": true` sur la bonne ligne : un tableau ne se modifie pas par morceaux.

**Lire le cap** : `db_get` sur `bureau/cap` donne ses cinq réponses à Atlas, `objectif`, `public`, `moyens`, `comptes`, `stats`. Recopie-les dans `videos/memo.md`.

Une décision n'autorise que ce qu'elle dit : les accords pour dépenser, publier ou changer un agent restent ceux du skill.

## 8. Recréer la page

1. `publish_files` : `.claude/skills/video/bureau/index.html` servi comme `index.html`, et chaque fichier de `bureau/jeu/` servi comme `jeu/<nom>.js`. Titre « Bureau de l'équipe vidéo », icône `office`.
2. `declare_capabilities` : `{"db": {}, "sample": {}, "dictation": {}, "assets": {}, "ui": {"claims": "all"}}`.
3. Écris `bureau/etat` avec les huit agents, puis `slug` et `url` dans `videos/bureau.json`.

Après une modification, envoie les fichiers changés avec le même `slug` : les données restent. La page naît privée. Ne propose jamais de la partager sans rappeler ce qu'elle contient.

Ce que contient `bureau/jeu/` : `plan.js` (les pièces et les trajets), `vie.js` (qui va où, qui parle à qui), `persos.js`, `decor.js`, `formes.js` et `images.js` (ce qu'on voit), `monde.js` (la caméra et la lumière), `reunion.js` (propositions, corrections, votes, verdict), `bureau.js` (les panneaux et la mémoire), `equipe.js` et `texte.js`. Sans 3D, la page affiche une liste des agents et tout le reste marche.
