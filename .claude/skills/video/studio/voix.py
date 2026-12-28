"""Une voix française gratuite, fabriquée sur la machine : pour minuter un épisode avant de payer la vraie, ou sans quota.

Modèle Kokoro-82M, sous licence Apache 2.0 ; sa voix française a appris sur le corpus SIWIS (CC BY 4.0).
"""
from __future__ import annotations

import hashlib
import sys
import urllib.request
from pathlib import Path

from . import analyse
from .commun import CACHE, ErreurStudio, environnement, executer
from .paroles import MotDit, ecrire_mots, repartir

SOURCE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
FICHIERS = {
    "kokoro-v1.0.int8.onnx": "6e742170d309016e5891a994e1ce1559c702a2ccd0075e67ef7157974f6406cb",
    "voices-v1.0.bin": "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d",
}
HZ = 24000

_PAROLE = r"""
import sys
import numpy as np
from kokoro_onnx import Kokoro
modele, voix, vitesse = sys.argv[1], sys.argv[2], float(sys.argv[3])
son, hz = Kokoro(modele, voix).create(sys.stdin.buffer.read().decode("utf-8"), voice="ff_siwis", speed=vitesse, lang="fr-fr")
assert hz == 24000
sys.stdout.buffer.write(np.asarray(son, np.float32).tobytes())
"""


def intact(fichier: Path, empreinte: str) -> bool:
    return fichier.is_file() and hashlib.sha256(fichier.read_bytes()).hexdigest() == empreinte


def modele() -> list[Path]:
    """Les deux fichiers du modèle, téléchargés une fois et vérifiés."""
    dossier = CACHE / "kokoro"
    dossier.mkdir(parents=True, exist_ok=True)
    chemins = []
    for nom, empreinte in FICHIERS.items():
        fichier = dossier / nom
        if not intact(fichier, empreinte):
            print(f"Première voix gratuite : téléchargement de {nom} (une seule fois)…", file=sys.stderr, flush=True)
            try:
                urllib.request.urlretrieve(SOURCE + nom, fichier)
            except OSError as e:
                raise ErreurStudio(f"Téléchargement impossible de {nom} : {e}") from None
            if not intact(fichier, empreinte):
                raise ErreurStudio(f"{nom} n'est pas le fichier attendu : il ne sera pas utilisé.")
        chemins.append(fichier)
    return chemins


def parler(texte: str, sortie: Path, vitesse: float = 1.0) -> tuple[Path, list[MotDit]]:
    """Dit le texte dans « sortie », puis minute ses mots comme pour une vraie voix."""
    texte = " ".join(texte.split())
    if not texte:
        raise ErreurStudio("Rien à dire : le texte est vide.")
    if not 0.5 <= vitesse <= 1.5:
        raise ErreurStudio("La vitesse va de 0.5 à 1.5.")
    fichiers = modele()
    python = environnement("voix", "kokoro_onnx", "kokoro-onnx==0.7.0", "la voix gratuite")
    son = executer([python, "-c", _PAROLE, *fichiers, vitesse], entree=texte.encode("utf-8")).stdout
    if not son:
        raise ErreurStudio("La voix gratuite n'a rien rendu.")
    sortie.parent.mkdir(parents=True, exist_ok=True)
    executer(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", HZ, "-ac", 1, "-i", "-", "-ar", 48000, sortie], entree=son)
    try:
        return analyse.transcrire(sortie, texte)[:2]
    except ErreurStudio:
        mots = repartir(texte, 0.0, len(son) / 4 / HZ)
        return ecrire_mots(sortie, mots), mots
