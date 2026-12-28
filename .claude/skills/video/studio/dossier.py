"""Dossier privé : les fichiers de l'équipe vont et viennent entre videos/ et la base du bureau.

Le dépôt peut être public et la machine effacée après la session. Rien de ce qui concerne les
vidéos n'est donc confié à git : les textes et les voix sont copiés dans la base du bureau, les
images dans ses fichiers. Ce module prépare les envois et relit les copies. Il n'envoie rien.
"""
from __future__ import annotations

import base64
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

from . import commun, equipe
from .commun import EXT_IMAGES, ErreurStudio

EQUIPE = "equipe"  # mémo, statistiques, veilles, stratégies et chartes, communs à tous les épisodes
TEXTES = {".md", ".json", ".csv", ".svg", ".html", ".txt"}
AUDIOS = {".mp3", ".m4a", ".ogg", ".wav"}
MEDIAS = EXT_IMAGES | {".mp4", ".webm"}
IGNORES = {"LISEZ-MOI.md", "bureau.json"}
MODELES = Path(__file__).resolve().parents[1] / "modeles"

DOCUMENT = 200_000  # la base refuse un document de plus de 256 Kio
LOT = 900_000       # et un envoi de plus de 960 Kio
AUDIO_MAX = 2_000_000


def _empreinte(donnees: bytes) -> str:
    return hashlib.sha256(donnees).hexdigest()


def racine(quoi: str) -> Path:
    return commun.VIDEOS if quoi == EQUIPE else commun.VIDEOS / quoi


def _fichiers(quoi: str) -> list[Path]:
    base = racine(quoi)
    if quoi == EQUIPE:
        trouves = [p for p in base.glob("*") if p.is_file()]
        for d in ("veille", "strategie", "chartes"):
            trouves += (base / d).glob("*")
    else:
        if not base.is_dir():
            raise ErreurStudio(f"L'épisode « {quoi} » n'existe pas dans videos/.")
        trouves = [p for d in (".", "medias", "audio") for p in (base / d).glob("*")]
    return sorted(p for p in trouves if p.is_file() and p.name[0] != "." and p.name not in IGNORES
                  and not p.name.endswith(".bureau"))


class Copie:
    """Ce que le bureau contient déjà, lu dans le fichier rendu par « db_list » avec as_file."""

    def __init__(self, fichier: Path | None):
        self.versions: dict[str, int] = {}
        self.documents: dict[str, dict] = {}
        self.textes: dict[str, str] = {}
        self.medias: dict[str, dict] = {}
        parties: dict[str, dict[int, dict]] = {}
        for ligne in (Path(fichier).read_text(encoding="utf-8").splitlines() if fichier else []):
            if not ligne.strip():
                continue
            try:
                d = json.loads(ligne)
                nom, contenu = d["id"], d["data"]
            except (json.JSONDecodeError, KeyError, TypeError):
                raise ErreurStudio(f"{fichier} n'est pas une copie du bureau : relancer « db_list » avec as_file.") from None
            self.versions[nom], self.documents[nom] = d["version"], contenu
            self.textes.update(contenu.get("textes", {}))
            self.medias.update(contenu.get("medias", {}))
            if "base64" in contenu:
                parties.setdefault(contenu["fichier"], {})[contenu["partie"]] = contenu
        self.audios: dict[str, bytes] = {}
        for chemin, morceaux in parties.items():
            total = next(iter(morceaux.values()))["parties"]
            if sorted(morceaux) == list(range(1, total + 1)):
                donnees = base64.b64decode("".join(morceaux[i]["base64"] for i in range(1, total + 1)))
                if _empreinte(donnees) == morceaux[1]["sha256"]:
                    self.audios[chemin] = donnees


class Synchro:
    """Empreintes déjà vues ici : elles distinguent un fichier en retard d'un vrai désaccord."""

    def __init__(self, quoi: str):
        self.fichier = commun.VIDEOS / ".synchro.json"
        self.tout = json.loads(self.fichier.read_text(encoding="utf-8")) if self.fichier.is_file() else {}
        self.vues: dict[str, list[str]] = self.tout.setdefault(quoi, {})

    def connait(self, chemin: str, empreinte: str) -> bool:
        return empreinte in self.vues.get(chemin, [])

    def noter(self, chemin: str, empreinte: str) -> None:
        liste = self.vues.setdefault(chemin, [])
        if empreinte not in liste:
            liste.append(empreinte)

    def ecrire(self) -> None:
        self.fichier.write_text(json.dumps(self.tout), encoding="utf-8")


def _chemin_sur(quoi: str, chemin: str) -> Path:
    """Un chemin lu dans la base ne sort jamais du dossier et ne touche pas aux fichiers réservés."""
    p = PurePosixPath(chemin)
    permis = p.suffix.lower() in TEXTES | AUDIOS | MEDIAS
    if p.is_absolute() or not permis or any(x.startswith(".") for x in p.parts) or p.name in IGNORES:
        raise ErreurStudio(f"Chemin refusé dans la copie du bureau : {chemin}")
    return racine(quoi) / p


def preparer(quoi: str, copie: Copie, forcer: bool = False) -> dict:
    """Compare videos/ à la copie du bureau et écrit les documents à envoyer dans videos/.envoi/."""
    base, synchro = racine(quoi), Synchro(quoi)
    fichiers = {p.relative_to(base).as_posix(): p for p in _fichiers(quoi)}

    def absents(distants: dict, empreinte) -> dict:
        """Au bureau mais pas ici : retiré exprès s'il y était déjà passé, sinon jamais rapporté, donc gardé."""
        gardes = {c: v for c, v in distants.items() if c not in fichiers and not synchro.connait(c, empreinte(v))}
        messages.extend(f"{c} : absent ici, gardé au bureau." for c in gardes)
        return gardes

    messages: list[str] = []
    textes = absents(copie.textes, lambda t: _empreinte(t.encode()))
    audios = absents(copie.audios, _empreinte)
    medias = absents(copie.medias, lambda m: m["sha256"])
    nouveaux = []
    connues = {m["sha256"] for m in copie.medias.values()}
    for chemin, p in fichiers.items():
        ext, donnees = p.suffix.lower(), p.read_bytes()
        e = _empreinte(donnees)
        if ext in TEXTES:
            distant = copie.textes.get(chemin)
            if distant is not None and distant.encode() != donnees and not forcer \
                    and not synchro.connait(chemin, _empreinte(distant.encode())):
                messages.append(f"{chemin} : le bureau a une autre version, jamais vue ici. Lancer « restaurer » d'abord.")
                textes[chemin] = distant
                continue
            textes[chemin] = donnees.decode("utf-8")
        elif ext in AUDIOS:
            if len(donnees) > AUDIO_MAX:
                messages.append(f"{chemin} : {len(donnees) / 1e6:.1f} Mo, trop lourd. Le convertir en MP3 pour le garder.")
                continue
            audios[chemin] = donnees
        elif ext in MEDIAS and not any(p.with_suffix(x).is_file() for x in (".svg", ".html")):  # un dessin se refait
            medias[chemin] = {"sha256": e, "taille": len(donnees)}
            if e not in connues:
                nouveaux.append(str(p))
        else:
            continue
        synchro.noter(chemin, e)

    documents: dict[str, dict] = {}
    page: dict[str, str] = {}
    for chemin in sorted(textes):
        if len(json.dumps(textes[chemin], ensure_ascii=False).encode()) > DOCUMENT:
            messages.append(f"{chemin} : trop long pour être gardé (plus de {DOCUMENT // 1000} Ko).")
            continue
        if page and len(json.dumps({**page, chemin: textes[chemin]}, ensure_ascii=False).encode()) > DOCUMENT:
            documents[f"textes-{len(documents) + 1}"] = {"textes": page}
            page = {}
        page[chemin] = textes[chemin]
    if page:
        documents[f"textes-{len(documents) + 1}"] = {"textes": page}
    for chemin, donnees in audios.items():
        code, e = base64.b64encode(donnees).decode(), _empreinte(donnees)
        morceaux = [code[i:i + DOCUMENT] for i in range(0, len(code), DOCUMENT)]
        for i, morceau in enumerate(morceaux, 1):
            documents[f"audio-{e[:10]}-{i}"] = {"fichier": chemin, "partie": i, "parties": len(morceaux), "sha256": e, "base64": morceau}
    if medias:
        documents["medias"] = {"medias": medias}

    envoi = commun.VIDEOS / ".envoi"
    envoi.mkdir(parents=True, exist_ok=True)
    for ancien in envoi.glob(f"{quoi}-*.json"):
        ancien.unlink()
    lots, taille = [[]], 0
    for nom, contenu in documents.items():
        if copie.documents.get(nom) == contenu:
            continue
        fichier = envoi / f"{quoi}-{nom}.json"
        fichier.write_text(json.dumps(contenu, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        entree = {"op": "set", "path": f"dossier/{quoi}/fichiers/{nom}", "file_path": str(fichier)}
        if nom in copie.versions:
            entree["ifVersion"] = copie.versions[nom]
        if taille + fichier.stat().st_size > LOT and lots[-1]:
            lots.append([])
            taille = 0
        lots[-1].append(entree)
        taille += fichier.stat().st_size
    synchro.ecrire()
    return {
        "lots": [x for x in lots if x],
        "medias": nouveaux,
        "perimes": [{"op": "delete", "path": f"dossier/{quoi}/fichiers/{n}", "ifVersion": v}
                    for n, v in copie.versions.items() if n not in documents],
        "messages": messages,
    }


def restaurer(quoi: str, copie: Copie, forcer: bool = False) -> dict:
    """Remet dans videos/ ce que le bureau garde. Un travail local non sauvegardé n'est jamais écrasé."""
    synchro, ecrits, messages = Synchro(quoi), [], []
    for chemin, donnees in {**{c: t.encode() for c, t in copie.textes.items()}, **copie.audios}.items():
        p = _chemin_sur(quoi, chemin)
        actuel = p.read_bytes() if p.is_file() else None
        if actuel is not None and actuel != donnees and not forcer:
            if synchro.connait(chemin, _empreinte(donnees)):
                messages.append(f"{chemin} : version d'ici plus récente, gardée. Penser à la sauvegarde.")
                continue
            if not synchro.connait(chemin, _empreinte(actuel)):
                p.with_name(p.name + ".bureau").write_bytes(donnees)
                messages.append(f"{chemin} : deux versions différentes. Celle du bureau est dans {p.name}.bureau, à comparer.")
                continue
        if actuel != donnees:
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(donnees)
            ecrits.append(chemin)
        synchro.noter(chemin, _empreinte(donnees))
    if "echanges.md" in ecrits:  # le bureau a déjà ces messages
        equipe.Partis().noter(quoi)
    if quoi == EQUIPE:
        for modele in sorted(MODELES.glob("*")):
            if not (commun.VIDEOS / modele.name).exists():
                commun.VIDEOS.mkdir(parents=True, exist_ok=True)
                (commun.VIDEOS / modele.name).write_bytes(modele.read_bytes())
                ecrits.append(modele.name)
    elif ecrits:
        for d in ("medias", "audio", "rushes", "rendus"):
            (racine(quoi) / d).mkdir(parents=True, exist_ok=True)
    synchro.ecrire()
    manquants = {c: m for c, m in copie.medias.items() if not _chemin_sur(quoi, c).is_file()}
    return {"ecrits": ecrits, "messages": messages, "medias": manquants}


AUTEURS = {"1-script": "plume", "2-plans": "iris", "3-son": "echo", "4-montage": "cut", "5-publication": "viral", "6-bilan": "viral",
           "7-lancement": "carl", "comptes": "carl", "veille": "vigie", "strategie": "atlas"}


def travail(fichier: Path, titre: str, resume: str, version: int | None = None, video: str | None = None, affiche: str | None = None) -> dict:
    """Le document qui montre un travail terminé sur la page du bureau, avec le texte complet de l'agent."""
    fichier = Path(fichier).resolve()
    if not fichier.is_file():
        raise ErreurStudio(f"Fichier introuvable : {fichier}")
    dossier_ = fichier.parent.name
    auteur = AUTEURS.get(fichier.stem) or AUTEURS.get(dossier_)
    if not auteur:
        raise ErreurStudio(f"{fichier.name} : auteur inconnu. Fichiers attendus : {', '.join(AUTEURS)}.")
    contenu = {"agent": auteur, "titre": titre, "resume": resume, "texte": fichier.read_text(encoding="utf-8"),
               "projet": "" if dossier_ in AUTEURS or fichier.parent == commun.VIDEOS.resolve() else dossier_, "date": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
    contenu.update({k: v for k, v in (("video", video), ("affiche", affiche)) if v})
    envoi = commun.VIDEOS / ".envoi"
    envoi.mkdir(parents=True, exist_ok=True)
    nom = f"{dossier_}-{fichier.stem}"
    sortie = envoi / f"travail-{nom}.json"
    sortie.write_text(json.dumps(contenu, ensure_ascii=False), encoding="utf-8")
    entree = {"op": "set", "path": f"travaux/{nom}", "file_path": str(sortie)}
    return {**entree, "ifVersion": version} if version else entree


def ranger_medias(quoi: str, copie: Copie, fichiers: list[Path]) -> list[str]:
    """Remet à leur place des images rapportées du bureau, reconnues à leur empreinte."""
    par_empreinte = {m["sha256"]: c for c, m in copie.medias.items()}
    ranges = []
    for f in fichiers:
        donnees = Path(f).read_bytes()
        chemin = par_empreinte.get(_empreinte(donnees))
        if not chemin:
            raise ErreurStudio(f"{f} ne correspond à aucun média de « {quoi} ».")
        p = _chemin_sur(quoi, chemin)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(donnees)
        ranges.append(chemin)
    return ranges
