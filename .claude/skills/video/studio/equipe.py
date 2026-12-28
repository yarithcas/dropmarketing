"""Les agents se parlent : messages d'un agent à l'autre, votes, décisions d'Atlas.

Les messages d'un épisode sont dans videos/<épisode>/echanges.md, une ligne chacun, que tout le
monde peut lire. Ce module les écrit, retrouve ceux qui attendent une réponse, et prépare leur
copie pour le bureau. Il n'envoie rien.
"""
from __future__ import annotations

import json
import re
import secrets
import unicodedata
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from . import commun
from .commun import ErreurStudio

AGENTS = ("vigie", "plume", "iris", "echo", "cut", "viral", "carl", "atlas")
GENRES = ("idee", "correction", "question", "reponse", "vote", "verdict")
OUVERTS = ("idee", "correction", "question")  # ceux qui méritent une réponse
STATUTS = ("adoptee", "a_valider", "validee", "refusee")
LONGUEUR = 400
LIGNE = re.compile(r"^- (\d{4}-\d\d-\d\d \d\d:\d\d:\d\d) · (\w+) → (\w+) · (\w+) · (.+?) `(\w{6})`$")
EN_TETE = "# Ce que les agents se disent\n\nÉcrit par « studio.py dire ». Heures UTC.\n\n"


def identifiant(nom: str, permis=AGENTS) -> str:
    """« Écho », « echo » ou « ÉCHO » désignent le même agent."""
    simple = unicodedata.normalize("NFKD", nom.strip().lower()).encode("ascii", "ignore").decode()
    if simple not in permis:
        raise ErreurStudio(f"« {nom} » est inconnu. Au choix : {', '.join(permis)}.")
    return simple


def _dossier(episode: str) -> Path:
    d = commun.VIDEOS / episode
    if Path(episode).name != episode or not d.is_dir():
        raise ErreurStudio(f"L'épisode « {episode} » n'existe pas dans videos/.")
    return d


def _heure() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0)


def dire(episode: str, de: str, a: str, genre: str, texte: str) -> str:
    """Ajoute un message au carnet de l'épisode."""
    de, a = identifiant(de), identifiant(a, (*AGENTS, "tous", "vous"))
    genre, texte = identifiant(genre, GENRES), " ".join(texte.split())
    if de == a:
        raise ErreurStudio("Un message s'adresse à quelqu'un d'autre.")
    if not texte:
        raise ErreurStudio("Le message est vide.")
    if len(texte) > LONGUEUR:
        raise ErreurStudio(f"{len(texte)} caractères : {LONGUEUR} au plus. Dire l'essentiel, le détail va dans ton fichier.")
    carnet = _dossier(episode) / "echanges.md"
    ligne = f"- {_heure():%Y-%m-%d %H:%M:%S} · {de} → {a} · {genre} · {texte} `{secrets.token_hex(3)}`\n"
    # Deux agents peuvent écrire en même temps : une seule écriture, en fin de fichier.
    with carnet.open("a", encoding="utf-8") as f:
        f.write((EN_TETE if f.tell() == 0 else "") + ligne)
    return ligne.strip()


def lire(episode: str) -> list[dict]:
    carnet = _dossier(episode) / "echanges.md"
    lignes = carnet.read_text(encoding="utf-8").splitlines() if carnet.is_file() else []
    return [dict(zip(("quand", "de", "a", "genre", "texte", "id"), m.groups())) for m in map(LIGNE.match, lignes) if m]


def sans_reponse(messages: list[dict]) -> list[dict]:
    """Un message attend tant que son destinataire n'a rien répondu à son auteur depuis."""
    return [m for i, m in enumerate(messages) if m["genre"] in OUVERTS and m["a"] in AGENTS
            and not any(r["genre"] == "reponse" and r["de"] == m["a"] and r["a"] in (m["de"], "tous") for r in messages[i + 1:])]


class Partis:
    """Les messages déjà copiés au bureau, pour ne les envoyer qu'une fois."""

    def __init__(self):
        self.fichier = commun.VIDEOS / ".echanges.json"
        self.tout: dict[str, list[str]] = json.loads(self.fichier.read_text(encoding="utf-8")) if self.fichier.is_file() else {}

    def noter(self, episode: str) -> int:
        connus = set(self.tout.get(episode, []))
        tous = [m["id"] for m in lire(episode)]
        self.tout[episode] = tous
        self.fichier.write_text(json.dumps(self.tout), encoding="utf-8")
        return len(set(tous) - connus)


def _envoi(nom: str, contenu: dict, chemin: str) -> dict:
    d = commun.VIDEOS / ".envoi"
    d.mkdir(parents=True, exist_ok=True)
    f = d / f"{nom}.json"
    f.write_text(json.dumps(contenu, ensure_ascii=False), encoding="utf-8")
    return {"op": "set", "path": chemin, "file_path": str(f)}


def a_envoyer(episode: str) -> list[dict]:
    partis = set(Partis().tout.get(episode, []))
    return [_envoi(f"echange-{m['id']}", {"de": m["de"], "a": m["a"], "genre": m["genre"], "texte": m["texte"], "episode": episode,
                                          "maj": m["quand"].replace(" ", "T") + "Z"}, f"echanges/{episode}-{m['id']}")
            for m in lire(episode) if m["id"] not in partis][:50]


def conseil(fichier: Path) -> tuple[dict, dict, str]:
    """Vérifie le compte rendu d'un conseil et le prépare pour la page. Les voix sont comptées ici, jamais à la main."""
    try:
        r = json.loads(Path(fichier).read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise ErreurStudio(f"Fichier introuvable : {fichier}") from None
    except json.JSONDecodeError as e:
        raise ErreurStudio(f"{fichier} : JSON invalide, ligne {e.lineno}.") from None
    manque = [c for c in ("sujet", "propositions", "votes", "choix", "verdict", "decisions") if not r.get(c)]
    if manque:
        raise ErreurStudio(f"Il manque : {', '.join(manque)}.")
    propositions = [{"lettre": "ABCDEF"[i], "titre": str(p["titre"]).strip(), "auteur": identifiant(p["auteur"]), "texte": str(p.get("texte", "")).strip()}
                    for i, p in enumerate(r["propositions"][:6])]
    if len(propositions) < 2:
        raise ErreurStudio("Un vote demande au moins deux propositions.")
    lettres = [p["lettre"] for p in propositions]

    def lettre(x, qui):
        if x not in lettres:
            raise ErreurStudio(f"{qui} : « {x} » n'est pas une proposition. Au choix : {', '.join(lettres)}.")
        return x

    votes = {identifiant(k): lettre(v, k) for k, v in r["votes"].items()}
    if "atlas" in votes:
        raise ErreurStudio("Atlas ne vote pas : il examine, puis il tranche.")
    choix = lettre(r["choix"], "atlas")
    voix = Counter(votes.values())
    mieux = max(voix.values())
    minoritaire = voix[choix] < mieux
    if minoritaire and len(str(r["verdict"])) < 40:
        raise ErreurStudio("Atlas choisit contre la majorité : son verdict doit dire pourquoi.")
    decisions = []
    for d in r["decisions"]:
        statut = d.get("statut", "adoptee")
        if statut not in STATUTS:
            raise ErreurStudio(f"Statut inconnu : {statut}. Au choix : {', '.join(STATUTS)}.")
        decisions.append({"texte": str(d["texte"]).strip(), "responsable": identifiant(d["responsable"]), "statut": statut})
    fin = _heure()
    a = lambda: f"{fin:%Y-%m-%dT%H:%M:%SZ}"
    messages = [{"qui": p["auteur"], "texte": p["texte"] or p["titre"], "a": a(), "lettre": p["lettre"], "idee": p["titre"]} for p in propositions]
    for c in r.get("corrections", []):
        m = {"qui": identifiant(c["de"]), "texte": str(c["texte"]).strip(), "a": a(), "sur": lettre(c["sur"], c["de"])}
        if c.get("titre"):
            m["idee"] = str(c["titre"]).strip()
            next(p for p in propositions if p["lettre"] == m["sur"]).update(titre=m["idee"], corrigee=True)
        messages.append(m)
    messages.append({"qui": "atlas", "texte": str(r["verdict"]).strip(), "a": a(), "verdict": True, "choix": choix})
    document = {"sujet": str(r["sujet"]).strip(), "debut": r.get("debut") or a(), "fin": a(), "etat": "terminee", "longue": False, "avec": None,
                "messages": messages, "propositions": [{k: v for k, v in p.items() if k != "texte"} for p in propositions],
                "votes": votes, "choix": choix, "decisions": decisions}
    nom = f"{fin:%Y%m%d-%H%M%S}-conseil"
    compte = ", ".join(f"{p['lettre']} « {p['titre']} » : {voix[p['lettre']]}" for p in propositions)
    return document, _envoi(f"reunion-{nom}", document, f"reunions/{nom}"), compte + (" (Atlas choisit contre la majorité)" if minoritaire else "")
