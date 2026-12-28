"""Lire des rushes : contenu, plans, silences, parole transcrite, coupes proposées, statistiques."""
from __future__ import annotations

import csv
import json
import re
import statistics
from pathlib import Path

import numpy as np

from .commun import VIDEOS, ErreurStudio, environnement, executer, sonder
from .paroles import MotDit, aligner, ecrire_mots, mal_entendus, mots_de, plus_grand_trou

HESITATIONS = {"euh", "heu", "hum", "hmm", "bah", "ben"}


def silences(fichier: Path, seuil: int = -35, duree: float = 0.4) -> list[tuple[float, float]]:
    rapport = executer(["ffmpeg", "-nostats", "-i", fichier, "-vn", "-af", f"silencedetect=n={seuil}dB:d={duree}",
                        "-f", "null", "-"]).stderr.decode("utf-8", "replace")
    debuts = [max(0.0, float(x)) for x in re.findall(r"silence_start: (-?[\d.]+)", rapport)]
    fins = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", rapport)]
    fins += [sonder(fichier)["duree"]] * (len(debuts) - len(fins))
    return list(zip(debuts, fins))


def changements_de_plan(fichier: Path, seuil: float = 0.3) -> list[float]:
    rapport = executer(["ffmpeg", "-nostats", "-i", fichier, "-an", "-vf",
                        f"scale=320:-2,select='gt(scene,{seuil})',showinfo", "-f", "null", "-"]).stderr.decode("utf-8", "replace")
    return [float(x) for x in re.findall(r"pts_time:([\d.]+)", rapport)]


_TRANSCRIPTION = r"""
import json, sys
import numpy as np
from faster_whisper import WhisperModel
modele, passages = sys.argv[1], json.loads(sys.argv[2])
son = np.frombuffer(sys.stdin.buffer.read(), np.float32)
m = WhisperModel(modele, device="cpu", compute_type="int8")
mots = []
for debut, fin in passages or [(0, len(son) / 16000)]:
    segments, _ = m.transcribe(son[int(debut * 16000):int(fin * 16000)], language="fr", word_timestamps=True,
                               vad_filter=not passages, condition_on_previous_text=False)
    mots += [{"mot": w.word.strip(), "debut": debut + w.start, "fin": debut + w.end} for s in segments for w in s.words]
print(json.dumps(mots))
"""


def recaler(mots: list[MotDit], son: np.ndarray, marge: float = 0.03) -> list[MotDit]:
    """La transcription étire un mot dans le silence voisin : on le ramène sur le son.

    Le silence se mesure par rapport à la voix. Un souffle de bande ou de pièce n'est donc pas une parole.
    """
    pas = 160  # 10 ms à 16 kHz
    n = len(son) // pas
    niveau = 10 * np.log10((son[:n * pas].reshape(n, pas) ** 2).mean(1) + 1e-12)
    bords = np.diff(np.concatenate([[False], niveau < np.percentile(niveau, 95) - 20, [False]]).astype(int))
    creux = [(a / 100, b / 100) for a, b in zip(np.flatnonzero(bords == 1), np.flatnonzero(bords == -1)) if b - a >= 12]
    sortie = []
    for m in mots:
        debut, fin = m.debut, m.fin
        for a, b in creux:
            if a - 0.15 <= debut < b < fin:
                debut = b - marge
            if debut < a < fin <= b + 0.15:
                fin = a + marge
        sortie.append(MotDit(m.mot, float(debut), float(max(fin, debut + 0.04))))
    return sortie


def transcrire(fichier: Path, texte: str | None = None, modele: str = "small") -> tuple[Path, list[MotDit], list[MotDit]]:
    """Écrit « <fichier>.mots.json » et rend les mots, puis ceux du script qui n'ont pas été reconnus.

    Avec le texte du script, garde son orthographe exacte. L'écoute se fait à l'aveugle, sans montrer
    le script : un mot mal prononcé se voit, et le minutage est plus juste.
    """
    if not sonder(fichier)["audio"]:
        raise ErreurStudio(f"{fichier.name} n'a pas de son à transcrire.")
    python = environnement("venv", "faster_whisper", "faster-whisper", "la transcription")
    brut = executer(["ffmpeg", "-v", "error", "-i", fichier, "-map", "0:a:0", "-ac", 1, "-ar", 16000, "-f", "f32le", "-"]).stdout

    def ecouter(passages: list) -> list[MotDit]:
        p = executer([python, "-c", _TRANSCRIPTION, modele, json.dumps(passages)], entree=brut)
        return [MotDit(m["mot"], m["debut"], m["fin"]) for m in json.loads(p.stdout.decode().strip().splitlines()[-1]) if m["mot"]]

    mots = ecouter([])
    if texte and plus_grand_trou(mots_de(texte), mots) >= 12:  # le filtre des silences jette aussi les chuchotements
        fins, debuts = [0.0] + [m.fin for m in mots], [m.debut for m in mots] + [len(brut) / 4 / 16000]
        mots = sorted(mots + ecouter([(a, b) for a, b in zip(fins, debuts) if b - a >= 1]), key=lambda m: m.debut)
    if not mots:
        raise ErreurStudio(f"Aucune parole reconnue dans {fichier.name}.")
    doutes = mal_entendus(mots_de(texte), mots) if texte else []
    if texte:
        mots = aligner(mots_de(texte), mots, fichier.name)
    mots = recaler(mots, np.frombuffer(brut, np.float32))
    return ecrire_mots(fichier, mots), mots, [mots[i] for i in doutes]


def coupes(fichier: Path, mots: list[MotDit], pause: float = 0.45, marge: float = 0.08) -> list[dict]:
    """Garde la parole, retire les silences et les hésitations : des scènes prêtes à coller."""
    utiles = [m for m in mots if re.sub(r"\W", "", m.mot.lower()) not in HESITATIONS]
    if not utiles:
        raise ErreurStudio("Aucun mot utile dans la transcription.")
    blocs = [[utiles[0]]]
    for a, b in zip(utiles, utiles[1:]):
        if b.debut - a.fin > pause:
            blocs.append([b])
        else:
            blocs[-1].append(b)
    fin_fichier = sonder(fichier)["duree"]
    return [{
        "id": f"r{i}", "source": fichier.name, "garder_son": "voix",
        "debut": round(max(0, bloc[0].debut - marge), 2),
        "duree": round(min(fin_fichier, bloc[-1].fin + marge) - max(0, bloc[0].debut - marge), 2),
        "note": " ".join(m.mot for m in bloc),
    } for i, bloc in enumerate(blocs, 1)]


# --------------------------------------------------------------------------- statistiques

COLONNES = ["date", "episode", "plateforme", "heures", "duree", "vues", "retention_3s", "duree_moyenne",
            "completion", "partages", "enregistrements", "commentaires", "jaime", "abonnes", "note"]
MESURES = [("retention_3s", "Rétention à 3 s", "%"), ("duree_moyenne", "Durée moyenne vue", "s"),
           ("completion", "Vue jusqu'au bout", "%"), ("partages_pour_mille", "Partages pour 1 000 vues", ""),
           ("abonnes_pour_mille", "Abonnés pour 1 000 vues", ""), ("vues", "Vues", "")]


def lire_statistiques(fichier: Path | None = None) -> list[dict]:
    fichier = fichier or VIDEOS / "statistiques.csv"
    if not fichier.is_file():
        raise ErreurStudio(f"Pas de statistiques : {fichier} n'existe pas encore.")
    lignes = []
    with open(fichier, encoding="utf-8-sig", newline="") as f:
        for numero, brut in enumerate(csv.DictReader(f), 2):
            ligne = {k: (v or "").strip() for k, v in brut.items() if k}
            if not ligne.get("episode"):
                continue
            for cle in COLONNES[3:-1]:
                valeur = ligne.get(cle, "").replace("\u202f", "").replace("\u00a0", "").replace(" ", "").replace("%", "").replace(",", ".")
                try:
                    ligne[cle] = float(valeur) if valeur else None
                except ValueError:
                    raise ErreurStudio(f"{fichier.name}, ligne {numero} : « {cle} » vaut « {ligne[cle]} », il faut un nombre.") from None
            vues = ligne.get("vues")
            for cle, source in (("partages_pour_mille", "partages"), ("abonnes_pour_mille", "abonnes")):
                ligne[cle] = round(ligne[source] / vues * 1000, 1) if vues and ligne.get(source) is not None else None
            lignes.append(ligne)
    return lignes


def bilan_statistiques(lignes: list[dict], episode: str | None = None) -> str:
    """Compare un épisode à la médiane des autres vidéos du compte, sans jamais compléter un chiffre manquant."""
    if not lignes:
        return "Aucune vidéo dans statistiques.csv."
    cible = [l for l in lignes if l["episode"] == episode] if episode else lignes[-1:]
    if not cible:
        raise ErreurStudio(f"Aucune statistique pour « {episode} ». Épisodes : {', '.join(dict.fromkeys(l['episode'] for l in lignes))}.")
    sortie = []
    for l in cible:
        autres = [x for x in lignes if x is not l and x.get("plateforme") == l.get("plateforme")]
        sortie.append(f"{l['episode']} ({l.get('plateforme') or 'plateforme non précisée'}, {l.get('date') or 'date inconnue'})")
        for cle, nom, unite in MESURES:
            valeur = l.get(cle)
            reference = [x[cle] for x in autres if x.get(cle) is not None]
            if valeur is None:
                sortie.append(f"  {nom} : non fourni")
            elif not reference:
                sortie.append(f"  {nom} : {valeur:g}{unite} (aucune autre vidéo pour comparer)")
            else:
                mediane = statistics.median(reference)
                ecart = f", soit {(valeur / mediane - 1) * 100:+.0f} %" if mediane else ""
                sortie.append(f"  {nom} : {valeur:g}{unite} contre {mediane:g}{unite} d'habitude{ecart}")
        n = len(autres)
        sortie.append(f"  Base de comparaison : {n} vidéo{'s' if n > 1 else ''} sur la même plateforme. " + (
            "Trop peu pour conclure : traiter tout écart comme une piste à retester." if n < 5 else
            "Assez pour repérer une tendance, pas pour prouver une cause."))
    return "\n".join(sortie)
