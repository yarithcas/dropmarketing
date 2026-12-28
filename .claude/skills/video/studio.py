#!/usr/bin/env python3
"""Studio vidéo : l'outil de l'équipe. « studio.py --help » liste les commandes."""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
import tempfile
import time
import unicodedata
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

try:
    from studio import commun, paroles
    from studio.commun import FORMATS, VIDEOS, ErreurStudio
except ImportError as e:
    sys.exit(f"Il manque une bibliothèque Python : {e.name}. Installer avec : pip install pillow numpy")

MODELE = {
    "titre": "", "format": "9:16", "ips": 30, "charte": "dropmarketing",
    "scenes": [{"id": "s1", "paroles": "Écrire ici ce que dit la voix pendant cette scène.", "fond": "sombre"}],
    "textes": [{"id": "accroche", "texte": "L'accroche, *ici*", "style": "accroche", "scene": "s1", "position": "haut"}],
    "sous_titres": True,
    "audio": {"musique": {"ambiance": "suspense"}, "bruitages": []},
}
DOSSIERS = ("medias", "audio", "rushes", "rendus")


def afficher(constats) -> int:
    graves = [c for c in constats if c.grave]
    for c in constats:
        print(("À CORRIGER  " if c.grave else "à regarder  ") + c.message)
    if not constats:
        print("Contrôle : aucun problème.")
    else:
        print(f"Contrôle : {len(graves)} à corriger, {len(constats) - len(graves)} à regarder.")
    return 1 if graves else 0


def relatif(p: Path) -> str:
    try:
        return str(Path(p).resolve().relative_to(Path.cwd()))
    except ValueError:
        return str(p)


def nouveau(a) -> int:
    sans_accent = unicodedata.normalize("NFKD", a.nom.lower().replace("œ", "oe")).encode("ascii", "ignore").decode()
    nom = re.sub(r"[^a-z0-9]+", "-", sans_accent).strip("-")[:60]
    if not nom:
        raise ErreurStudio("Donner un nom avec des lettres ou des chiffres.")
    dossier = VIDEOS / nom
    if dossier.exists():
        raise ErreurStudio(f"{relatif(dossier)} existe déjà.")
    for d in DOSSIERS:
        (dossier / d).mkdir(parents=True)
    modele = {**MODELE, "titre": a.nom}
    if commun.lire_reglages(VIDEOS).get("vote"):
        modele["scenes"] = [*MODELE["scenes"], {"id": "vote", "duree": 6, "fond": "sombre"}]
        modele["vote"] = {"scene": "vote", "question": "La question, *ici* ?", "a": "Le premier choix", "b": "Le second choix"}
    (dossier / "montage.json").write_text(json.dumps(modele, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Créé : {relatif(dossier)} (medias/, audio/, rushes/, rendus/, montage.json)")
    return 0


def plan(m) -> None:
    print(f"{m.d.get('titre') or m.dossier.name} | {m.format} | {m.duree:.1f} s | {len(m.scenes)} scènes"
          + (f" | variante {m.variante}" if m.variante else ""))
    for s in m.scenes:
        quoi = " ".join(x.mot for x in s.mots) or s.d.get("note", "")
        source = s.source.name if s.source else "fond"
        print(f"  {s.debut / m.ips:5.1f}–{(s.debut + s.images) / m.ips:4.1f}  {s.id:12} {source:24.24} {quoi[:70]}")


def ouvrir(a, echelle=1.0):
    from studio.rendu import Montage
    return Montage(a.projet, getattr(a, "variante", None), getattr(a, "format", None), echelle)


def verifier(a) -> int:
    from studio.controle import verifier_montage
    m = ouvrir(a)
    plan(m)
    try:
        return afficher(verifier_montage(m))
    finally:
        m.fermer()


def apercu(a) -> int:
    from studio.controle import dessiner_zones, planche_montage
    m = ouvrir(a, 0.5 if a.a is None else 1.0)
    dossier = m.dossier / "rendus"
    try:
        if a.a is None:
            sortie = planche_montage(m, dossier / f"planche{'-' + m.variante if m.variante else ''}.png", a.zones)
        else:
            image = m.image(min(m.images - 1, max(0, round(a.a * m.ips))))
            image = dessiner_zones(image, m) if a.zones else image
            sortie = dossier / f"image-{a.a:g}s.png"
            sortie.parent.mkdir(parents=True, exist_ok=True)
            image.save(sortie)
        plan(m)
        print(f"À regarder : {relatif(sortie)}")
    finally:
        m.fermer()
    return 0


def rendre(a) -> int:
    from studio.audio import mixer
    from studio.controle import planche_montage, verifier_fichier, verifier_montage
    from studio.rendu import encoder
    code = 0
    from studio.rendu import Montage
    variantes = [a.variante]
    if a.toutes:
        variantes = [None, *Montage(a.projet, None, a.format, 0.25).variantes]
    for variante in variantes:
        t = time.time()
        m = Montage(a.projet, variante, a.format, 0.5 if a.brouillon else 1.0)
        constats = verifier_montage(m)
        if any(c.grave for c in constats) and not (a.brouillon or a.forcer):
            plan(m)
            afficher(constats)
            print("Rendu annulé. Corriger, ou ajouter --brouillon pour voir quand même.")
            return 1
        nom = "-".join(x for x in (m.dossier.name, variante, m.format.replace(":", "x"), "brouillon" if a.brouillon else None) if x)
        sortie = m.dossier / "rendus" / f"{nom}.mp4"
        sortie.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory() as tmp:
            son = Path(tmp, "son.wav")
            mesures = mixer(m, son)
            encoder(m, sortie, son if mesures else None, a.brouillon)
        if m.mots:
            sortie.with_suffix(".srt").write_text(paroles.en_srt(m.mots), encoding="utf-8")
        vue = planche_montage(m, sortie.with_name(f"{nom}-planche.png"))
        m.fermer()
        plan(m)
        # Les avertissements du mixage arrivent après le premier contrôle.
        connus = {c.message for c in constats}
        from studio.controle import Constat
        constats += [Constat(False, x) for x in dict.fromkeys(m.avertissements) if x not in connus]
        constats += verifier_fichier(sortie, m, mesures)
        code = max(code, afficher(constats))
        if mesures:
            ecart = mesures.get("ecart_voix_musique")
            print(f"Son : {mesures.get('lufs_final', mesures['lufs']):.1f} LUFS, crête {mesures.get('crete_finale')} dB"
                  + (f", voix {ecart:.0f} dB au-dessus de la musique" if ecart is not None else ""))
        print(f"Vidéo : {relatif(sortie)} ({sortie.stat().st_size / 1e6:.1f} Mo, rendue en {time.time() - t:.0f} s)")
        if not a.brouillon:
            print(f"Pour le bureau : {', '.join(relatif(x) for x in pour_le_bureau(sortie))}")
        print(f"Planche à regarder : {relatif(vue)}")
    return code


def pour_le_bureau(video: Path) -> tuple[Path, Path]:
    """Une copie légère à regarder sur la page du bureau, et son image de couverture."""
    legere, couverture = video.with_name(video.stem + "-bureau.mp4"), video.with_name(video.stem + "-couverture.jpg")
    commun.executer(["ffmpeg", "-v", "error", "-y", "-i", video, "-vf", "scale='min(720,iw)':-2", "-c:v", "libx264", "-preset", "fast",
                     "-crf", 25, "-c:a", "copy", "-movflags", "+faststart", legere])
    commun.executer(["ffmpeg", "-v", "error", "-y", "-ss", 0.8, "-i", video, "-frames:v", 1, "-q:v", 3, couverture])
    return legere, couverture


def dessiner(a) -> int:
    from studio import dessin
    from studio.controle import planche
    chemin = Path(a.projet)
    dossier = (chemin if chemin.is_dir() else VIDEOS / a.projet).resolve()
    if not (dossier / "medias").is_dir():
        raise ErreurStudio(f"Pas de dossier medias/ dans « {a.projet} ». Créer l'épisode avec « nouveau ».")
    plans = [dessin.Plan(p) for p in dessin.sources(dossier / "medias")]
    if a.plans:
        inconnus = set(a.plans) - {p.source.stem for p in plans}
        if inconnus:
            raise ErreurStudio(f"Plans introuvables : {', '.join(sorted(inconnus))}. Plans dessinés : {', '.join(p.source.stem for p in plans)}.")
        plans = [p for p in plans if p.source.stem in a.plans]
    if not plans:
        raise ErreurStudio(f"Aucun plan dessiné (.svg ou .html) dans {relatif(dossier / 'medias')}.")
    a_faire = plans if a.brouillon or a.forcer else [p for p in plans if not p.a_jour]
    if not a_faire:
        print("Tous les plans dessinés sont à jour.")
        return 0
    t = time.time()
    vues = dessin.dessiner(a_faire, a.format, brouillon=a.brouillon)
    vue = planche(vues, dossier / "rendus" / "dessins.png", 1600)
    for p in a_faire:
        print(f"  {p.source.stem:12} " + (f"{p.duree:.1f} s" if p.images > 1 else "image fixe")
              + ("" if a.brouillon else f"  {relatif(p.sortie)}"))
    print(f"{len(a_faire)} plan(s) en {time.time() - t:.0f} s. Planche à regarder : {relatif(vue)}")
    return 0


def sauvegarde(a) -> int:
    from studio import dossier
    copie = dossier.Copie(a.copie)
    r = dossier.preparer(a.quoi, copie, a.forcer)
    for m in r["messages"]:
        print("à regarder  " + m)
    if r["medias"]:
        print("À envoyer avec upload_asset (name = le nom du fichier) :")
        print(json.dumps([{"name": Path(m).name, "path": m} for m in r["medias"]], ensure_ascii=False))
    for i, lot in enumerate(r["lots"], 1):
        print(f"Lot {i} sur {len(r['lots'])}, à passer tel quel dans « files » de db_write_files :")
        print(json.dumps(lot, ensure_ascii=False))
    if r["perimes"]:
        print("Copies périmées, à passer dans « ops » de db_write :")
        print(json.dumps(r["perimes"], ensure_ascii=False))
    if not (r["lots"] or r["medias"] or r["perimes"]):
        print("Le bureau a déjà tout.")
    return 0


def travail(a) -> int:
    from studio import dossier
    print("À passer dans « files » de db_write_files :")
    print(json.dumps([dossier.travail(a.fichier, a.titre, a.resume, a.version, a.video, a.affiche)], ensure_ascii=False))
    return 0


def dire(a) -> int:
    from studio import equipe
    print("Noté : " + equipe.dire(a.episode, a.de, a.a, a.genre, a.texte)[2:])
    return 0


def echanges(a) -> int:
    from studio import equipe
    if a.envoyes:
        print(f"{equipe.Partis().noter(a.episode)} message(s) marqué(s) comme envoyés.")
        return 0
    attendent = equipe.sans_reponse(equipe.lire(a.episode))
    print("Sans réponse :" if attendent else "Personne n'attend de réponse.")
    for m in attendent:
        print(f"  {m['a']}, de {m['de']} ({m['genre']}) : {m['texte']}")
    envois = equipe.a_envoyer(a.episode)
    if envois:
        print(f"À passer dans « files » de db_write_files, puis lancer « echanges {a.episode} --envoyes » :")
        print(json.dumps(envois, ensure_ascii=False))
    return 0


def conseil(a) -> int:
    from studio import equipe
    _, envoi, compte = equipe.conseil(Path(a.fichier))
    print(f"Voix : {compte}")
    print("À passer dans « files » de db_write_files :")
    print(json.dumps([envoi], ensure_ascii=False))
    return 0


def restaurer(a) -> int:
    from studio import dossier
    copie = dossier.Copie(a.copie)
    if a.medias:
        print("Remis en place : " + ", ".join(dossier.ranger_medias(a.quoi, copie, a.medias)))
    r = dossier.restaurer(a.quoi, copie, a.forcer)
    for m in r["messages"]:
        print("à regarder  " + m)
    print("Restauré : " + (", ".join(r["ecrits"]) or "rien, tout était déjà là"))
    if r["medias"]:
        print("Images à rapporter avec read_asset (les retrouver dans list_assets par leur sha256), puis « --medias <fichiers> » :")
        for c, m in r["medias"].items():
            print(f"  {c}  {m['taille'] / 1e6:.1f} Mo  sha256 {m['sha256']}")
    return 0


def controler(a) -> int:
    from studio.controle import planche_video, verifier_fichier
    fichier = Path(a.fichier)
    infos = commun.sonder(fichier)
    if infos["video"]:
        v = infos["video"]
        print(f"{fichier.name} : {v['largeur']}×{v['hauteur']}, {v['ips']:.2f} images/s, {infos['duree']:.1f} s, {infos['taille'] / 1e6:.1f} Mo")
        print(f"Planche à regarder : {relatif(planche_video(fichier, fichier.with_name(fichier.stem + '-planche.png')))}")
    return afficher(verifier_fichier(fichier))


def analyser(a) -> int:
    from studio.analyse import changements_de_plan, silences
    from studio.controle import planche_video
    fichier = Path(a.fichier)
    infos = commun.sonder(fichier)
    v = infos["video"]
    print(f"{fichier.name} : {infos['duree']:.2f} s" + (f", {v['largeur']}×{v['hauteur']}, {v['ips']:.2f} images/s" if v else "")
          + (", avec son" if infos["audio"] else ", sans son"))
    if v:
        plans = changements_de_plan(fichier)
        print(f"Changements de plan : {', '.join(f'{t:.2f}' for t in plans) or 'aucun'}")
        print(f"Planche à regarder : {relatif(planche_video(fichier, fichier.with_name(fichier.stem + '-planche.png'), a.images))}")
    if infos["audio"]:
        print("Silences : " + (", ".join(f"{d:.2f}–{f:.2f}" for d, f in silences(fichier)) or "aucun"))
    return 0


def texte_ou_fichier(x: str | None) -> str | None:
    """Le texte lui-même, ou celui d'un fichier. Un texte long n'est jamais pris pour un nom de fichier."""
    try:
        return Path(x).read_text(encoding="utf-8") if x and Path(x).is_file() else x
    except OSError:
        return x


def transcrire(a) -> int:
    from studio import analyse
    sortie, mots, doutes = analyse.transcrire(Path(a.fichier), texte_ou_fichier(a.texte), a.modele)
    print(" ".join(m.mot for m in mots))
    if doutes:
        print("À réécouter, entendu autrement que le script : " + ", ".join(f"« {m.mot} » à {m.debut:.1f} s" for m in doutes))
    print(f"{len(mots)} mots, de {mots[0].debut:.2f} à {mots[-1].fin:.2f} s : {relatif(sortie)}")
    return 0


def parler(a) -> int:
    from studio import voix
    _, mots = voix.parler(texte_ou_fichier(a.texte), Path(a.sortie), a.vitesse)
    print(f"{relatif(Path(a.sortie))} : {mots[-1].fin:.1f} s, {len(mots)} mots minutés. Voix gratuite, à faire écouter à l'utilisateur.")
    return 0


def coupes(a) -> int:
    from studio import analyse
    fichier = Path(a.fichier)
    mots = paroles.lire_mots(fichier)
    if mots is None:
        mots = analyse.transcrire(fichier)[1]
    liste = analyse.coupes(fichier, mots, a.pause)
    for c in liste:
        c["source"] = f"{fichier.parent.name}/{fichier.name}"
    print(json.dumps(liste, ensure_ascii=False, indent=1))
    garde = sum(c["duree"] for c in liste)
    print(f"{len(liste)} plans, {garde:.1f} s gardées sur {commun.sonder(fichier)['duree']:.1f} s.", file=sys.stderr)
    return 0


def sons(a) -> int:
    from studio.audio import ecrire_wav, sonie
    from studio.sons import AMBIANCES, BRUITAGES, bruitage, musique
    if not a.nom:
        print("Bruitages :")
        for nom, (_, duree, usage) in BRUITAGES.items():
            print(f"  {nom:13} {duree:.1f} s  {usage}")
        print("Musiques :")
        for nom, r in AMBIANCES.items():
            print(f"  {nom:13} {r['tempo']} bpm  {r['but']}")
        return 0
    son = musique(a.nom, a.duree or 30, a.envolee) if a.nom in AMBIANCES else bruitage(a.nom, a.duree)
    sortie = Path(a.sortie or f"{a.nom}.wav")
    sortie.parent.mkdir(parents=True, exist_ok=True)
    ecrire_wav(son, sortie)
    print(f"{relatif(sortie)} : {len(son) / 48000:.1f} s, {sonie(son):.1f} LUFS")
    return 0


def statistiques(a) -> int:
    from studio import analyse
    print(analyse.bilan_statistiques(analyse.lire_statistiques(), a.episode))
    return 0


def diagnostic(_) -> int:
    import numpy
    import PIL
    from studio import texte
    ok = True
    for outil in ("ffmpeg", "ffprobe"):
        present = shutil.which(outil)
        ok &= bool(present)
        print(f"{outil:14} {present or 'ABSENT : installer ffmpeg (apt install ffmpeg, brew install ffmpeg)'}")
    if ok:
        encodeurs = commun.executer(["ffmpeg", "-hide_banner", "-encoders"]).stdout.decode()
        print(f"{'H.264':14} {'libx264' if 'libx264' in encodeurs else 'ABSENT : il faut un ffmpeg avec libx264'}")
        ok &= "libx264" in encodeurs
    print(f"{'Python':14} {sys.version.split()[0]}, Pillow {PIL.__version__}, numpy {numpy.__version__}")
    for nom in ("Inter Black", "Inter Bold"):
        print(f"{nom:14} {texte.chemin_police(nom)}")
    print(f"{'emojis':14} {'en couleur' if texte.police_emoji() else 'absents'}")
    for quoi, dossier in (("transcription", "venv"), ("voix gratuite", "voix")):
        print(f"{quoi:14} {'prête' if (commun.CACHE / dossier).is_dir() else 'installée au premier usage'}")
    try:
        commun.executer(["node", "-e", "require('playwright')"])
        print(f"{'dessins':14} prêts")
    except ErreurStudio:
        print(f"{'dessins':14} indisponibles : il faut Node et Playwright (le montage marche sans)")
    for x in texte.avertissements:
        print("à regarder     " + x)
    return 0 if ok else 1


def main() -> int:
    p = argparse.ArgumentParser(prog="studio.py", description="Montage vidéo de l'équipe : du montage.json au MP4 contrôlé.")
    s = p.add_subparsers(dest="commande", required=True, metavar="commande")

    def commande(nom, fonction, aide, *arguments):
        q = s.add_parser(nom, help=aide, description=aide)
        q.set_defaults(fonction=fonction)
        for drapeaux, options in arguments:
            q.add_argument(*drapeaux, **options)

    projet = (["projet"], {"help": "nom de l'épisode dans videos/, dossier ou montage.json"})
    variante = (["--variante"], {"help": "nom d'une variante du montage"})
    format_ = (["--format"], {"choices": list(FORMATS), "help": "remplace le format du montage"})
    fichier = (["fichier"], {"help": "fichier audio ou vidéo"})
    commande("nouveau", nouveau, "crée le dossier d'un épisode", (["nom"], {}))
    commande("verifier", verifier, "minutage et contrôle, sans rendu", projet, variante, format_)
    commande("apercu", apercu, "planche de toutes les scènes, ou une image précise", projet, variante, format_,
             (["--a"], {"type": float, "metavar": "SECONDES", "help": "une seule image, en pleine taille"}),
             (["--zones"], {"action": "store_true", "help": "montre ce que l'application cache"}))
    commande("rendre", rendre, "rend le MP4, le contrôle et sort une planche", projet, variante, format_,
             (["--toutes"], {"action": "store_true", "help": "rend aussi toutes les variantes"}),
             (["--brouillon"], {"action": "store_true", "help": "petite taille, rapide, sans blocage"}),
             (["--forcer"], {"action": "store_true", "help": "rend malgré les points à corriger"}))
    commande("dessiner", dessiner, "dessine et anime les plans SVG d'un épisode, sans crédits", (["projet"], {"help": "nom de l'épisode"}),
             (["plans"], {"nargs": "*", "help": "seulement ces plans, par exemple s1 s4"}),
             (["--format"], {"choices": list(FORMATS), "default": "9:16"}),
             (["--brouillon"], {"action": "store_true", "help": "planche rapide : début, milieu et fin de chaque plan"}),
             (["--forcer"], {"action": "store_true", "help": "redessine aussi les plans à jour"}))
    quoi = (["quoi"], {"help": "nom d'un épisode, ou « equipe » pour le mémo, les veilles, les stratégies et les statistiques"})
    copie = (["copie"], {"nargs": "?", "help": "fichier rendu par db_list avec as_file"})
    commande("sauvegarde", sauvegarde, "prépare la copie privée d'un dossier vers le bureau", quoi, copie,
             (["--forcer"], {"action": "store_true", "help": "remplace la version du bureau en cas de désaccord"}))
    commande("travail", travail, "prépare un travail terminé pour la page du bureau", (["fichier"], {"help": "par exemple videos/ep1/1-script.md"}),
             (["--titre"], {"required": True}), (["--resume"], {"required": True, "help": "une ou deux phrases"}),
             (["--version"], {"type": int, "help": "version du document, s'il existe déjà au bureau"}),
             (["--video"], {"help": "opaque_id de la copie légère"}), (["--affiche"], {"help": "opaque_id de la couverture, ou d'une image à montrer seule"}))
    commande("dire", dire, "écrit un message d'un agent à un autre dans le carnet de l'épisode", (["episode"], {}),
             (["de"], {"help": "qui parle"}), (["a"], {"help": "à qui : un agent, « tous » ou « vous » (l'actionnaire)"}),
             (["genre"], {"help": "idee, correction, question, reponse, vote ou verdict"}), (["texte"], {"help": "une ou deux phrases"}))
    commande("echanges", echanges, "montre les messages sans réponse et prépare leur copie pour le bureau", (["episode"], {}),
             (["--envoyes"], {"action": "store_true", "help": "à lancer une fois les messages copiés au bureau"}))
    commande("conseil", conseil, "compte les voix d'un conseil et prépare son compte rendu pour le bureau", (["fichier"], {"help": "le compte rendu, en JSON"}))
    commande("restaurer", restaurer, "remet dans videos/ ce que le bureau garde", quoi, copie,
             (["--medias"], {"nargs": "+", "metavar": "FICHIER", "help": "images rapportées avec read_asset"}),
             (["--forcer"], {"action": "store_true", "help": "remplace la version d'ici en cas de désaccord"}))
    commande("controler", controler, "contrôle un MP4 existant", fichier)
    commande("analyser", analyser, "regarde un rush : plans, silences, planche", fichier,
             (["--images"], {"type": int, "default": 14}))
    commande("transcrire", transcrire, "minute chaque mot d'une voix (gratuit, en local)", fichier,
             (["--texte"], {"help": "texte exact du script, ou fichier texte : garde son orthographe"}),
             (["--modele"], {"default": "small", "help": "tiny, base, small, medium"}))
    commande("parler", parler, "dit un texte avec une voix française gratuite, en local", (["texte"], {"help": "le texte, ou un fichier texte"}),
             (["--sortie"], {"required": True, "help": "par exemple videos/ep1/audio/essai.wav"}),
             (["--vitesse"], {"type": float, "default": 1.0, "help": "de 0.5 à 1.5"}))
    commande("coupes", coupes, "retire silences et hésitations d'une prise parlée", fichier,
             (["--pause"], {"type": float, "default": 0.45}))
    commande("sons", sons, "liste ou fabrique une musique ou un bruitage", (["nom"], {"nargs": "?"}),
             (["--duree"], {"type": float}), (["--envolee"], {"type": float, "help": "instant où la musique monte"}),
             (["--sortie"], {}))
    commande("statistiques", statistiques, "compare un épisode au reste du compte", (["episode"], {"nargs": "?"}))
    commande("diagnostic", diagnostic, "vérifie les outils installés")
    a = p.parse_args()
    try:
        return a.fonction(a)
    except ErreurStudio as e:
        print(f"Erreur : {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
