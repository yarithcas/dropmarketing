# Comptes et publication

Le manuel de Carl. Vérifié le 28 décembre 2026. Les menus changent souvent : décris le geste, pas seulement le nom du bouton, et corrige cette page quand un écran a changé.

## Sommaire

1. Ce que l'utilisateur fait lui-même
2. Ouvrir les comptes
3. Les quatre chemins de publication
4. Buffer, pas à pas
5. Kit prêt à poster
6. Modèle de `videos/comptes.md`

## 1. Ce que l'utilisateur fait lui-même

| Geste | Pourquoi |
|---|---|
| Créer le compte | Les conditions d'Instagram interdisent de créer un compte de façon automatique sans permission. TikTok interdit les outils et scripts qui contournent ses systèmes, dont la création de comptes en masse |
| Donner son téléphone ou son e-mail, sa date de naissance, recevoir le code | Ce sont ses données, et la preuve qu'une personne est là |
| Choisir et taper le mot de passe | Personne d'autre ne doit le connaître |
| Accepter les conditions, payer | Cela l'engage |

Sources : help.instagram.com/termsofuse ; tiktok.com, Règles communautaires, « Intégrité et authenticité », en vigueur depuis le 24 septembre 2026.

## 2. Ouvrir les comptes

### Ce que Carl prépare avant

| | TikTok | Instagram |
|---|---|---|
| Nom d'utilisateur | 24 signes au plus, modifiable une fois tous les 30 jours | 30 signes au plus : lettres, chiffres, points, tirets bas |
| Bio | Compter 80 signes : les sources ne sont pas d'accord au-delà | 150 signes |
| Photo | Carrée, affichée en rond : rien dans les coins | Pareil |

Un nom de 24 signes au plus et une bio de 80 signes marchent donc sur les deux. Ces limites viennent de guides (bitly.com, sendible.com, wordcountertool.net), pas des pages officielles : l'application a raison en cas de désaccord.

### Le guide à donner à l'utilisateur

**Sur chaque réseau, cinq minutes, avec son téléphone :**

1. Installe l'application, ou ouvre-la. Tu as déjà un compte personnel ? Va sur ton profil, touche ton nom en haut, puis « Ajouter un compte » : les deux restent séparés.
2. Choisis « Créer un compte ». Donne ton téléphone ou ton e-mail, ta vraie date de naissance, puis le code reçu.
3. Choisis un mot de passe que tu n'utilises nulle part ailleurs.
4. Recopie le nom d'utilisateur, le nom affiché et la bio préparés par Carl. Ajoute la photo.
5. Dans les réglages de sécurité, active la double authentification.
6. **Instagram** : passe en compte professionnel, « Créateur » pour une série de fiction, « Entreprise » pour une marque. **TikTok** : reste en compte personnel si l'objectif est le programme qui paie les créateurs. « Entreprise » seulement pour une marque, ou si l'outil de publication refuse le compte personnel et que l'utilisateur est d'accord.
7. Dis à Carl : « c'est fait », avec les noms choisis. Jamais le mot de passe.

Le compte professionnel permet de programmer et de voir les statistiques. Sur TikTok, un compte entreprise n'a pas accès aux chansons du catalogue général pour un usage commercial. L'équipe fabrique sa musique : ce n'est pas un problème.

## 3. Les quatre chemins de publication

Dans cet ordre :

| Chemin | Ce qu'il faut | Étiquette IA | Limites |
|---|---|---|---|
| **1. Buffer** (connecteur) | Un compte Buffer, les réseaux reliés, le connecteur ajouté dans Claude | Buffer a un réglage pour les vidéos Instagram, TikTok et YouTube Shorts. Le connecteur ne le montre pas forcément : regarde les champs de `create_post` | Gratuit : 3 réseaux, 10 publications programmées par réseau. Fichier de 100 Mo au plus |
| **2. Metricool** (connecteur) | Un compte Metricool, le connecteur ajouté dans Claude | Non documentée : à vérifier avant tout envoi | Gratuit : 1 marque, 20 publications par mois |
| **3. Chrome** | Claude dans Chrome, l'utilisateur déjà connecté à TikTok | TikTok Studio a un réglage « contenu généré par IA » avant l'envoi | 10 Mo par fichier : l'utilisateur dépose la vidéo lui-même. Rien ne prouve qu'Instagram permette l'étiquette depuis un ordinateur : pour Instagram, prends un autre chemin |
| **4. Kit prêt à poster** | Rien | L'utilisateur la pose dans l'application | L'utilisateur publie à la main, en deux minutes |

**La règle qui décide.** Si l'étiquette ne peut pas être posée par un chemin, ce chemin ne publie pas tout seul. Buffer sait envoyer une notification au lieu de publier (`notification`) : l'utilisateur ouvre l'application, active l'étiquette, publie.

**Publication automatique avec Buffer** : comptes Instagram créateur ou entreprise. Un compte Instagram personnel ne reçoit que des notifications. Pour TikTok, Buffer se contredit : sa page buffer.com/tiktok, lue le 28 décembre 2026, accepte les comptes personnels (« Buffer supports both business and personal TikTok accounts »), son centre d'aide demande un compte Entreprise. Essaie en personnel.

**À vérifier** : le programme de récompenses de TikTok refuse-t-il les comptes Entreprise ? Les pages officielles n'ont pas pu être lues le 28 décembre 2026. Dans le doute, ne fais jamais passer un compte TikTok en Entreprise sans l'accord de l'utilisateur.

**Programmer dans l'application** :
- Instagram : compte professionnel, 75 jours à l'avance au plus, 25 publications par jour au plus.
- TikTok Studio, sur ordinateur : TikTok écrit 10 jours sur une page et 30 jours sur une autre. Regarde les dates proposées. Une vidéo programmée ne se modifie plus : il faut la supprimer et l'envoyer de nouveau.

Les interfaces officielles de programmation (API) demandent une application validée par le réseau. Sans validation, TikTok ne publie qu'en privé. L'équipe n'en a pas besoin.

Sources : support.buffer.com, « Flagging posts as AI-generated in Buffer » ; buffer.com/pricing et sa documentation de connecteur ; metricool.com ; code.claude.com/docs/en/chrome ; help.instagram.com, « How to create and manage scheduled posts and Reels » ; postory.io, 22 décembre 2026 (les deux limites de TikTok) ; developers.tiktok.com. Lues les 27 et 28 décembre 2026.

## 4. Buffer, pas à pas

**La première fois, avec l'utilisateur :**

1. Il crée un compte gratuit sur buffer.com et y relie Instagram et TikTok. C'est Buffer qui ouvre les pages de connexion.
2. Il ajoute le connecteur Buffer dans les réglages de Claude, rubrique Connecteurs. Dans une conversation qui le permet, la conversation principale peut lui montrer la carte à cliquer.

**À chaque lancement :**

1. Charge les outils : ToolSearch, « +Buffer ». Lis les champs de `create_post` avant de t'en servir : ce sont eux qui font foi, pas cette page.
2. Retrouve l'identifiant des deux réseaux. Vérifie que le nom affiché est le bon compte.
3. Envoie la vidéo de `rendus/` avec `upload_asset`.
4. Cherche un champ pour l'étiquette IA. **Il existe** : active-le, et programme avec `automatic`. **Il n'existe pas** : programme avec `notification`, et préviens l'utilisateur qu'il devra activer l'étiquette dans l'application.
5. Sur Instagram, une vidéo seule est de type `reel`.
6. Relis la publication créée : compte, légende, heure et fuseau. Note son identifiant dans `7-lancement.md`.
7. Après l'heure prévue, demande à Buffer si elle est partie, puis ouvre le lien public.

## 5. Kit prêt à poster

Quand rien n'est connecté, l'utilisateur doit pouvoir publier en deux minutes. Donne-lui, dans la conversation :

1. la vidéo, à enregistrer sur son téléphone ;
2. la légende et les hashtags, dans un bloc à copier ;
3. les gestes : ouvrir l'application, toucher « + », choisir la vidéo, passer les effets sans rien ajouter, coller la légende, choisir la couverture à la seconde indiquée ;
4. **l'étiquette**. TikTok : « Autres options », puis « Contenu généré par IA ». Instagram : réglages avancés du Reel, « Ajouter l'étiquette IA ». Le nom exact peut changer ;
5. publier, épingler le commentaire, puis envoyer le lien à Carl.

## 6. Modèle de `videos/comptes.md`

```markdown
# Comptes

Tenu par Carl. Aucun mot de passe, aucun code, aucun téléphone, aucun e-mail.

## Identité

- Nom d'utilisateur : …
- Nom affiché : …
- Bio : …
- Photo : chartes/profil.png, dessinée par Iris

## État

| Réseau | Adresse du profil | Type | Double authentification | Chemin de publication |
|---|---|---|---|---|
| TikTok | à ouvrir | | | |
| Instagram | à ouvrir | | | |

## Calendrier

| Date et heure (fuseau) | Épisode | Réseau | État | Lien | Accord |
|---|---|---|---|---|---|

États : à préparer, prêt, programmé, en ligne, arrêté.
```
