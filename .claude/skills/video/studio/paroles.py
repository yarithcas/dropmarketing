"""Le temps des mots : lire, estimer, aligner et regrouper ce que dit la voix."""
from __future__ import annotations

import difflib
import functools
import json
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

from .commun import ErreurStudio, lire_json, sonder

DEBIT = 2.6            # mots par seconde d'une voix off française posée, pour les estimations
PAUSE_VIRGULE, PAUSE_POINT = 0.12, 0.32

# Mots qui ne finissent jamais un sous-titre : ils appartiennent à la suite.
_LIANTS = set(
    "le la les un une des de du d l à au aux et ou mais donc que qui ce cet cette ces son sa ses mon ma mes "
    "ton ta tes leur je tu il elle on nous vous ils elles en dans sur sous pour par avec sans ne se si y plus "
    "très trop c'est j'ai n'a s'est qu'il qu'elle est a".split()
)


@dataclass
class MotDit:
    mot: str
    debut: float
    fin: float


def normaliser(texte: str) -> str:
    decompose = unicodedata.normalize("NFKD", texte.lower().replace("œ", "oe").replace("æ", "ae"))
    return "".join(c for c in decompose if c.isalnum())


def mots_de(texte: str) -> list[str]:
    """Découpe en mots. La ponctuation isolée (« ? », « ! », « » ») suit le mot d'avant, « « » suit celui d'après."""
    sortie: list[str] = []
    ouvrant = ""
    for brut in re.sub(r"\[[^\]]*\]", " ", texte.replace("*", "")).split():
        if normaliser(brut):
            sortie.append(ouvrant + brut)
            ouvrant = ""
        elif brut == "«":
            ouvrant = "«\u00a0"
        elif sortie and brut not in "—–-":
            sortie[-1] += "\u00a0" + brut
    return sortie


def fichier_mots(media: Path) -> Path:
    return media.with_name(media.name + ".mots.json")


def lire_mots(media: Path) -> list[MotDit] | None:
    """Mots minutés rangés à côté du son (« voix.mp3.mots.json »), ou None s'il n'y en a pas."""
    fichier = fichier_mots(media)
    if not fichier.is_file():
        return None
    try:
        mots = [MotDit(str(m["mot"]).strip(), float(m["debut"]), float(m["fin"])) for m in lire_json(fichier)["mots"]]
    except (KeyError, TypeError, ValueError):
        raise ErreurStudio(
            f'{fichier.name} : il faut {{"mots": [{{"mot": "…", "debut": 0.0, "fin": 0.4}}]}}.'
        ) from None
    return [m for m in mots if m.mot]


def ecrire_mots(media: Path, mots: list[MotDit]) -> Path:
    fichier = fichier_mots(media)
    fichier.write_text(json.dumps(
        {"mots": [{"mot": m.mot, "debut": round(m.debut, 3), "fin": round(m.fin, 3)} for m in mots]},
        ensure_ascii=False, indent=1,
    ), encoding="utf-8")
    return fichier


def _poids(mot: str) -> float:
    """Durée relative d'un mot : ses lettres, plus la pause que sa ponctuation impose."""
    pause = PAUSE_POINT if re.search(r"[.!?…]\W*$", mot) else PAUSE_VIRGULE if re.search(r"[,;:]\W*$", mot) else 0
    return len(normaliser(mot)) + 1.5 + pause * DEBIT * 6


def duree_estimee(texte: str) -> float:
    mots = mots_de(texte)
    pauses = sum(PAUSE_POINT if re.search(r"[.!?…]\W*$", m) else PAUSE_VIRGULE if re.search(r"[,;:]\W*$", m) else 0
                 for m in mots[:-1])
    return len(mots) / DEBIT + pauses


def repartir(texte: str, debut: float, fin: float) -> list[MotDit]:
    """Minutage estimé : le temps disponible partagé selon la longueur des mots."""
    mots = mots_de(texte)
    if not mots:
        return []
    poids = [_poids(m) for m in mots]
    poids[-1] = len(normaliser(mots[-1])) + 1.5
    par_poids, t, sortie = (fin - debut) / sum(poids), debut, []
    for mot, p in zip(mots, poids):
        suivant = t + p * par_poids
        sortie.append(MotDit(mot, t, suivant))
        t = suivant
    return sortie


def _retrouvees(voulus: list[str], entendus: list[MotDit]) -> str:
    """Une marque par lettre du script : « o » si la transcription l'a entendue, « . » sinon."""
    voulu, entendu = ("".join(normaliser(m) for m in mots) for mots in (voulus, [m.mot for m in entendus]))
    marques = ["."] * len(voulu)
    for b in difflib.SequenceMatcher(None, voulu, entendu, autojunk=False).get_matching_blocks():
        if b.size > 1:
            marques[b.a:b.a + b.size] = "o" * b.size
    return "".join(marques)


def plus_grand_trou(voulus: list[str], entendus: list[MotDit]) -> int:
    """La plus longue suite de lettres du script que la transcription n'a pas entendue."""
    return max(map(len, _retrouvees(voulus, entendus).split("o")))


def mal_entendus(voulus: list[str], entendus: list[MotDit]) -> list[int]:
    """Les mots du script que la transcription n'a pas reconnus : souvent, des mots mal prononcés."""
    marques, sortie, i = _retrouvees(voulus, entendus), [], 0
    for rang, mot in enumerate(voulus):
        n = len(normaliser(mot))
        if n and marques[i:i + n].count(".") > n / 2:
            sortie.append(rang)
        i += n
    return sortie


def aligner(voulus: list[str], entendus: list[MotDit], ou: str = "la voix") -> list[MotDit]:
    """Garde l'orthographe du script et prend le minutage de l'enregistrement.

    L'alignement se fait lettre à lettre : « l'homme » en un ou deux mots, ou un nombre écrit
    en chiffres d'un côté et en lettres de l'autre, ne décale pas la suite.
    """
    temps: list[tuple[float, float]] = []
    entendu = ""
    for m in entendus:
        lettres = normaliser(m.mot)
        for i in range(len(lettres)):
            pas = (m.fin - m.debut) / len(lettres)
            temps.append((m.debut + i * pas, m.debut + (i + 1) * pas))
        entendu += lettres
    voulu = "".join(normaliser(m) for m in voulus)
    if not entendu or not voulu:
        raise ErreurStudio(f"Impossible d'aligner {ou} : le texte ou la transcription est vide.")
    apparieur = difflib.SequenceMatcher(None, voulu, entendu, autojunk=False)
    if apparieur.ratio() < 0.5:
        raise ErreurStudio(
            f"Les « paroles » des scènes ne correspondent pas à {ou} ({apparieur.ratio():.0%} de lettres "
            "communes). Copier dans « paroles » exactement le texte enregistré, dans l'ordre."
        )
    poses: list[tuple[float, float] | None] = [None] * len(voulu)
    for bloc in apparieur.get_matching_blocks():
        for k in range(bloc.size):
            poses[bloc.a + k] = temps[bloc.b + k]
    # Lettres sans correspondance : réparties entre leurs voisines.
    i = 0
    while i < len(poses):
        if poses[i] is None:
            j = i
            while j < len(poses) and poses[j] is None:
                j += 1
            avant = poses[i - 1][1] if i else entendus[0].debut
            apres = poses[j][0] if j < len(poses) else max(avant, entendus[-1].fin)
            pas = max(0.0, apres - avant) / (j - i)
            for k in range(i, j):
                poses[k] = (avant + (k - i) * pas, avant + (k - i + 1) * pas)
            i = j
        else:
            i += 1
    sortie, i = [], 0
    for mot in voulus:
        n = len(normaliser(mot))
        sortie.append(MotDit(mot, poses[i][0], max(poses[i][0] + 0.04, poses[i + n - 1][1])))
        i += n
    return sortie


@functools.lru_cache(maxsize=128)
def bornes_parole(chemin: str, _modifie: float) -> tuple[float, float]:
    """Début et fin de la parole dans un enregistrement, silences des extrémités exclus."""
    from .audio import decoder  # import tardif : audio.py n'est utile qu'ici et au mixage
    import numpy as np
    son = np.abs(decoder(Path(chemin))).max(axis=1)
    pas = 480
    niveaux = son[: len(son) // pas * pas].reshape(-1, pas).max(axis=1)
    if not len(niveaux) or niveaux.max() < 1e-4:
        return 0.0, len(son) / 48000
    actifs = np.flatnonzero(niveaux > niveaux.max() * 0.04)
    return actifs[0] * pas / 48000, (actifs[-1] + 1) * pas / 48000


def minuter_voix(media: Path, paroles: str | None) -> list[MotDit]:
    """Mots d'un enregistrement : transcription si elle existe, sinon estimation sur sa durée."""
    entendus = lire_mots(media)
    if entendus is not None:
        return aligner(mots_de(paroles), entendus, media.name) if paroles else entendus
    if not paroles:
        return []
    sonder(media)
    debut, fin = bornes_parole(str(media), media.stat().st_mtime)
    return repartir(paroles, debut, fin)


def grouper(mots: list[MotDit], maximum: int = 3, lettres: int = 20) -> list[list[MotDit]]:
    """Petits groupes à afficher, choisis pour couper là où l'on respire.

    On ne traverse jamais une fin de phrase ni un silence ; ensuite, le découpage le moins coûteux
    évite les virgules au milieu, les mots seuls et les fins de groupe sur « de », « le », « et »…
    """
    def coupure(i):  # obligatoire entre le mot i et le mot i + 1
        return i + 1 >= len(mots) or mots[i + 1].debut - mots[i].fin > 0.45 or re.search(r"[.!?…:;]\W*$", mots[i].mot)

    def cout(i, j):
        n, signes = j - i, sum(len(m.mot) + 1 for m in mots[i:j]) - 1
        c = 0.6 + (1.5 if n > maximum else 0) + (2 if signes > lettres else 0)
        c += 1.5 * sum(m.mot.endswith(",") for m in mots[i:j - 1])
        if not coupure(j - 1) and mots[j - 1].mot.lower().replace("’", "'") in _LIANTS:
            c += 2.5
        if n == 1 and not (coupure(i) and (i == 0 or coupure(i - 1))):
            c += 1.2
        return c

    meilleur: list = [None] * len(mots) + [(0.0, len(mots))]
    for i in range(len(mots) - 1, -1, -1):
        for j in range(i + 1, min(len(mots), i + maximum + 1) + 1):
            if j - i > 1 and (coupure(j - 2) or sum(len(m.mot) + 1 for m in mots[i:j]) - 1 > lettres + 5):
                break
            total = cout(i, j) + meilleur[j][0]
            if meilleur[i] is None or total < meilleur[i][0]:
                meilleur[i] = (total, j)
    groupes, i = [], 0
    while i < len(mots):
        j = meilleur[i][1]
        groupes.append(mots[i:j])
        i = j
    return groupes


def en_srt(mots: list[MotDit]) -> str:
    """Sous-titres classiques (deux lignes de 38 signes au plus), pour l'import dans les applications."""
    def horodater(t):
        ms = round(max(0, t) * 1000)
        return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"
    blocs = grouper(mots, maximum=12, lettres=70)
    sortie = []
    for i, bloc in enumerate(blocs):
        fin = bloc[-1].fin + 0.2
        if i + 1 < len(blocs):
            fin = min(fin, blocs[i + 1][0].debut)
        texte = " ".join(m.mot for m in bloc)
        if len(texte) > 38:
            milieu = min((abs(j - len(texte) / 2), j) for j, c in enumerate(texte) if c == " ")[1]
            texte = texte[:milieu] + "\n" + texte[milieu + 1:]
        sortie.append(f"{i + 1}\n{horodater(bloc[0].debut)} --> {horodater(fin)}\n{texte}\n")
    return "\n".join(sortie)
