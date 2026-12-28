# DropMarketing

Ce dépôt contient deux choses : la page d'accueil du site (`index.html`, `style.css`, `script.js`) et l'équipe vidéo.

## L'équipe vidéo

Huit agents créent et publient des vidéos courtes par IA : Vigie (veille), Plume (scénario), Iris (visuel), Écho (son), Cut (montage), Viral (réseaux), Carl (comptes et lancements), Atlas (direction).

- **Toute demande liée à une vidéo ou aux comptes Instagram et TikTok passe par eux** : charge le skill `video` et suis-le. Même chose quand l'utilisateur appelle un agent par son nom, parle d'une réunion, d'un vote, du bureau ou de l'actionnaire.
- Les agents se parlent, se corrigent et votent. Atlas examine les propositions et tranche. L'utilisateur est l'actionnaire : il peut intervenir et annuler à tout moment.
- Personne n'est remplacé, la stratégie ne change pas, rien n'est dépensé et rien n'est publié sans son accord.
- **Ce dépôt est public.** Les épisodes, la stratégie et les statistiques n'y vont jamais : `videos/` est ignoré par git et gardé dans le bureau, une page privée où l'utilisateur voit travailler l'équipe. Le skill dit comment restaurer et sauvegarder.
- La mémoire de l'équipe est dans `videos/memo.md`. Lis-la avant de commencer, mets-la à jour quand l'utilisateur donne une préférence.
- Les agents peuvent se servir de son navigateur avec Claude in Chrome, pour CapCut ou autre chose, dans les limites de `.claude/skills/video/references/navigateur.md`.
- Aucun chiffre inventé, aucun faux témoignage, aucune personne réelle imitée sans son accord, et toujours l'étiquette « contenu généré par IA ».

Parle français à l'utilisateur, simplement.

## Vérifier le moteur de montage

```bash
python3 -m unittest discover -s .claude/skills/video/tests
```

À lancer après toute modification de `.claude/skills/video/studio/`.
