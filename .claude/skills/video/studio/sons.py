"""Musiques et bruitages fabriqués par calcul : aucun enregistrement, donc aucun droit à payer."""
from __future__ import annotations

import functools

import numpy as np

from .commun import ErreurStudio

FE = 48000
CRETE = 0.5   # tous les bruitages sortent à −6 dB de crête ; « volume » les règle ensuite


def _temps(duree: float) -> np.ndarray:
    return np.arange(int(duree * FE)) / FE


def _bruit(n: int, graine: int = 0) -> np.ndarray:
    return np.random.default_rng(graine).standard_normal(n)


def filtrer(son: np.ndarray, bas: float = 0, haut: float = FE / 2, pente: float = 2.0) -> np.ndarray:
    """Passe-bande doux, par transformée de Fourier (sans décalage de phase)."""
    n = len(son)
    f = np.fft.rfftfreq(n, 1 / FE)
    gain = np.ones_like(f)
    if bas > 0:
        gain /= np.sqrt(1 + (bas / np.maximum(f, 1e-3)) ** (2 * pente))
    if haut < FE / 2:
        gain /= np.sqrt(1 + (f / haut) ** (2 * pente))
    return np.fft.irfft(np.fft.rfft(son, axis=0) * (gain if son.ndim == 1 else gain[:, None]), n, axis=0)


def _egaliser(son: np.ndarray, grave: float, aigu: float) -> np.ndarray:
    """Règle le grave (sous 130 Hz) et l'aigu (au-dessus de 2,5 kHz), en décibels."""
    f = np.maximum(np.fft.rfftfreq(len(son), 1 / FE), 1)
    db = grave / (1 + (f / 130) ** 3) + aigu / (1 + (2500 / f) ** 2)
    return np.fft.irfft(np.fft.rfft(son, axis=0) * (10 ** (db / 20))[:, None], len(son), axis=0)


def _pour_telephone(son: np.ndarray, part: float = 0.3) -> np.ndarray:
    """Un haut-parleur de téléphone ne rend rien sous 200 Hz.

    On ajoute aux sons trop graves leurs harmoniques (200 à 1 500 Hz) : l'oreille reconstitue
    le grave qu'elle n'entend pas.
    """
    def energies(x):
        spectre = (np.abs(np.fft.rfft(x, axis=0)) ** 2).sum(axis=1)
        f = np.fft.rfftfreq(len(x), 1 / FE)
        return spectre[f < 200].sum(), spectre[f >= 200].sum()
    bas, haut = energies(son)
    if haut >= part * (bas + haut):
        return son
    harmoniques = filtrer(np.tanh(son / np.abs(son).max() * 5), 200, 1500, 2)
    manque = max(0.0, part / (1 - part) * bas - haut)
    return son + harmoniques * np.sqrt(manque / max(1e-9, energies(harmoniques)[1]))


def _balayage(duree: float, f0: float, f1: float, graine: int, largeur: float = 0.32) -> np.ndarray:
    """Souffle dont la hauteur glisse de f0 à f1."""
    n = int(duree * FE)
    t, sortie = np.linspace(0, 1, n), np.zeros(n)
    bandes = np.geomspace(min(f0, f1), max(f0, f1), 14)
    for i, centre in enumerate(bandes):
        place = np.log(centre / f0) / np.log(f1 / f0)
        sortie += filtrer(_bruit(n, graine + i), centre / 1.18, centre * 1.18, 3) * np.exp(-((t - place) / largeur) ** 2)
    return sortie


def _cloche(freq: float, duree: float, partiels=((1, 1, 1), (2.76, .5, .6), (5.4, .25, .35), (8.9, .12, .2))) -> np.ndarray:
    t = _temps(duree)
    son = sum(a * np.sin(2 * np.pi * freq * r * t) * np.exp(-t / (duree * d * 0.3)) for r, a, d in partiels)
    return son * np.minimum(1, t / 0.002)


def _coup(f0: float, f1: float, duree: float, chute: float = 0.05) -> np.ndarray:
    """Percussion grave : la hauteur tombe de f0 à f1."""
    t = _temps(duree)
    phase = 2 * np.pi * np.cumsum(f1 + (f0 - f1) * np.exp(-t / chute)) / FE
    return np.sin(phase) * np.exp(-t / (duree * 0.28)) * np.minimum(1, t / 0.002)


def _poser(toile: np.ndarray, son: np.ndarray, a: float, gain: float = 1.0) -> None:
    i = int(a * FE)
    if i >= len(toile):
        return
    bout = son[: len(toile) - i]
    toile[i:i + len(bout)] += bout * gain


def reverberer(son: np.ndarray, duree: float = 1.4, part: float = 0.25, graine: int = 9) -> np.ndarray:
    """Salle artificielle : convolution par un bruit qui s'éteint, différent à gauche et à droite."""
    stereo = son if son.ndim == 2 else np.column_stack([son, son])
    n = int(duree * FE)
    t = np.arange(n) / FE
    total = len(stereo) + n
    sortie = np.vstack([stereo, np.zeros((n, 2))])
    for c in (0, 1):
        salle = filtrer(_bruit(n, graine + c), 180, 5200) * np.exp(-t / (duree * 0.22))
        salle /= np.sqrt((salle ** 2).sum())
        sortie[:, c] += part * np.fft.irfft(np.fft.rfft(stereo[:, c], total) * np.fft.rfft(salle, total), total)
    return sortie


def _traverser(son: np.ndarray, de: float = -0.7, vers: float = 0.7) -> np.ndarray:
    """Déplacement gauche → droite."""
    p = np.linspace(de, vers, len(son))
    return np.column_stack([son * np.cos((p + 1) * np.pi / 4), son * np.sin((p + 1) * np.pi / 4)]) * 1.2


# --------------------------------------------------------------------------- bruitages

def _whoosh(d):
    n = int(d * FE)
    return _traverser(_balayage(d, 350, 3800, 1) * np.sin(np.linspace(0, np.pi, n)) ** 1.6)


def _pop(d):
    t = _temps(d)
    return np.sin(2 * np.pi * np.cumsum(260 + 700 * np.exp(-t / 0.018)) / FE) * np.exp(-t / 0.028) * np.minimum(1, t / 0.001)


def _clic(d):
    t = _temps(d)
    return filtrer(_bruit(len(t), 3), 1500, 7000) * np.exp(-t / 0.004) + 0.5 * np.sin(2 * np.pi * 2400 * t) * np.exp(-t / 0.007)


def _ding(d):
    return reverberer(_cloche(1318.5, d), 1.0, 0.2)


def _notification(d):
    son = np.zeros(int(d * FE))
    _poser(son, _cloche(987.8, d * 0.8), 0, 0.8)
    _poser(son, _cloche(1318.5, d * 0.85), 0.12)
    return reverberer(son, 0.7, 0.15)


def _montee(d):
    t = np.linspace(0, 1, int(d * FE))
    sifflement = np.sin(2 * np.pi * np.cumsum(140 * 2 ** (3.2 * t)) / FE)
    son = (_balayage(d, 250, 7000, 5, 0.22) * 0.8 + 0.35 * sifflement) * t ** 2.2
    son[-int(0.015 * FE):] *= np.linspace(1, 0, int(0.015 * FE))
    return np.column_stack([son, np.roll(son, 220)])


def _impact(d):
    son = np.zeros(int(d * FE))
    _poser(son, _coup(130, 36, d * 0.95, 0.06), 0)
    choc = filtrer(_bruit(int(0.12 * FE), 7), 120, 2600)
    _poser(son, choc / np.abs(choc).max() * np.exp(-np.arange(len(choc)) / FE / 0.025), 0, 0.7)
    return np.tanh(reverberer(np.tanh(son * 1.8), 1.8, 0.35) * 2.2)


def _battement(d):
    """Cœur qui bat, environ 70 fois par minute."""
    son = np.zeros(int(d * FE))
    a = 0.02
    while a < d - 0.3:
        _poser(son, _coup(95, 48, 0.24, 0.03), a)
        _poser(son, _coup(80, 42, 0.22, 0.03), a + 0.24, 0.65)
        a += 0.86
    return np.tanh(son * 2.5)


def _grondement(d):
    n = int(d * FE)
    t = np.linspace(0, 1, n)
    son = filtrer(_bruit(n, 11), 35, 170, 2) + 0.5 * filtrer(_bruit(n, 12), 170, 420, 2)
    son *= np.sin(np.pi * t) ** 0.7 * (1 + 0.3 * np.sin(2 * np.pi * 1.3 * t * d))
    return np.column_stack([son, np.roll(son, 900)])


def _declic(d):
    """Déclencheur d'appareil photo : ouverture puis fermeture."""
    son = np.zeros(int(d * FE))
    for a, g, f in ((0.0, 1.0, 3200), (0.012, 0.6, 1800), (0.085, 0.9, 2500), (0.1, 0.5, 1200)):
        t = _temps(0.05)
        _poser(son, (filtrer(_bruit(len(t), int(f)), f * 0.5, f * 2.4)) * np.exp(-t / 0.006), a, g)
    return reverberer(son, 0.35, 0.12)


def _tictac(d):
    son = np.zeros(int(d * FE))
    for i in range(int(d / 0.5) + 1):
        t = _temps(0.05)
        f = 2300 if i % 2 == 0 else 1750
        _poser(son, (np.sin(2 * np.pi * f * t) + 0.4 * _bruit(len(t), i)) * np.exp(-t / 0.006), i * 0.5)
    return reverberer(son, 0.6, 0.18)


def _toctoc(d):
    son = np.zeros(int(d * FE))
    for i, a in enumerate((0.0, 0.2, 0.4)):
        t = _temps(0.16)
        coup = np.sin(2 * np.pi * 185 * t) * np.exp(-t / 0.03) + 0.5 * np.sin(2 * np.pi * 410 * t) * np.exp(-t / 0.018)
        bois = filtrer(_bruit(len(t), 20 + i), 300, 1800)
        _poser(son, coup + bois / np.abs(bois).max() * 0.5 * np.exp(-t / 0.01), a, (1, 0.85, 1)[i])
    return reverberer(son, 0.8, 0.25)


def _vibreur(d):
    t = _temps(d)
    motif = ((t % 1.0) < 0.55).astype(float)
    motif = np.convolve(motif, np.ones(480) / 480, "same")
    onde = np.tanh(3 * np.sin(2 * np.pi * 165 * t)) + 0.3 * np.sin(2 * np.pi * 660 * t)
    return onde * motif * (0.8 + 0.2 * np.sin(2 * np.pi * 27 * t))


def _glitch(d):
    r = np.random.default_rng(4)
    n = int(d * FE)
    son, i = np.zeros(n), 0
    while i < n:
        pas = int(r.uniform(0.008, 0.045) * FE)
        t = np.arange(min(pas, n - i)) / FE
        son[i:i + len(t)] = np.sign(np.sin(2 * np.pi * r.choice([110, 220, 440, 1760, 3300]) * t)) * r.choice([0, 0.5, 1])
        i += pas
    return filtrer(son, 200, 7000)


def _caisse(d):
    son = np.zeros(int(d * FE))
    _poser(son, _clic(0.05), 0, 0.8)
    for a, f in ((0.09, 2093), (0.13, 2637), (0.17, 3136)):
        _poser(son, _cloche(f, 0.7), a, 0.6)
    return reverberer(son, 0.6, 0.15)


def _pluie(d):
    n = int(d * FE)
    son = np.column_stack([filtrer(_bruit(n, 30 + c), 500, 9000, 1) for c in (0, 1)]) * 0.5
    r = np.random.default_rng(33)
    for _ in range(int(d * 26)):
        t = _temps(0.02)
        goutte = np.sin(2 * np.pi * r.uniform(1500, 4500) * t) * np.exp(-t / 0.003)
        i, c = int(r.uniform(0, max(1, n - len(t)))), r.integers(2)
        son[i:i + len(t), c] += goutte[: n - i] * r.uniform(0.3, 1.4)
    return son


def _vent(d):
    n = int(d * FE)
    t = _temps(d)[:n]
    voies = []
    for c in (0, 1):
        houle = 0.55 + 0.3 * np.sin(2 * np.pi * 0.17 * t + c) + 0.15 * np.sin(2 * np.pi * 0.41 * t + 2 * c)
        voies.append(filtrer(_bruit(n, 40 + c), 180, 700, 2) * houle)
    return np.column_stack(voies)


BRUITAGES = {
    "whoosh": (_whoosh, 0.45, "passage rapide, pour une transition"),
    "pop": (_pop, 0.12, "apparition d'un texte ou d'un objet"),
    "clic": (_clic, 0.06, "bouton, interrupteur"),
    "ding": (_ding, 1.0, "bonne idée, réussite"),
    "notification": (_notification, 0.8, "message reçu"),
    "vibreur": (_vibreur, 1.6, "téléphone qui vibre"),
    "caisse": (_caisse, 0.9, "vente, argent"),
    "montee": (_montee, 1.8, "tension qui grimpe ; finit net, à caler juste avant la révélation"),
    "impact": (_impact, 1.2, "révélation, choc"),
    "battement": (_battement, 2.6, "cœur qui bat, peur"),
    "grondement": (_grondement, 3.0, "menace sourde"),
    "tic-tac": (_tictac, 2.0, "temps qui presse"),
    "toc-toc": (_toctoc, 0.9, "on frappe à la porte"),
    "declic": (_declic, 0.3, "photo prise, souvenir figé"),
    "glitch": (_glitch, 0.35, "bug, réalité qui se dérègle"),
    "pluie": (_pluie, 6.0, "ambiance de pluie"),
    "vent": (_vent, 6.0, "ambiance de vent, extérieur désert"),
}


@functools.lru_cache(maxsize=64)
def bruitage(nom: str, duree: float | None = None) -> np.ndarray:
    if nom not in BRUITAGES:
        raise ErreurStudio(f"Bruitage « {nom} » inconnu. Bruitages fabriqués : {', '.join(BRUITAGES)}.")
    fabrique, defaut, _ = BRUITAGES[nom]
    son = fabrique(max(0.05, duree or defaut))
    son = son if son.ndim == 2 else np.column_stack([son, son])
    son = _pour_telephone(son - son.mean(axis=0))
    if nom in ("pluie", "vent", "grondement"):  # ambiances : entrée et sortie en douceur
        n = min(len(son) // 4, int(0.4 * FE))
        son[:n] *= np.linspace(0, 1, n)[:, None]
        son[-n:] *= np.linspace(1, 0, n)[:, None]
    return (son / np.abs(son).max() * CRETE).astype(np.float32)


# --------------------------------------------------------------------------- musiques

NOTES = {"do": 0, "do#": 1, "re": 2, "mib": 3, "mi": 4, "fa": 5, "fa#": 6, "sol": 7, "lab": 8, "la": 9, "sib": 10, "si": 11}


def _hz(note: str, octave: int) -> float:
    return 440.0 * 2 ** ((NOTES[note] - 9 + (octave - 4) * 12) / 12)


def _nappe(freqs, duree: float, brillance: float, graine: int) -> np.ndarray:
    """Accord tenu : harmoniques douces, légèrement désaccordées entre la gauche et la droite."""
    t = _temps(duree)
    sortie = np.zeros((len(t), 2))
    r = np.random.default_rng(graine)
    for f in freqs:
        for c in (0, 1):
            for ecart in (-0.0022, 0.0017):
                fd = f * (1 + ecart * (1 if c else -1))
                for k in range(1, 7):
                    if fd * k < 9000:
                        sortie[:, c] += np.sin(2 * np.pi * fd * k * t + r.uniform(0, 6.28)) / k ** (2.4 - brillance)
    enveloppe = np.minimum(1, t / min(0.5, duree / 4)) * np.minimum(1, (duree - t) / min(0.6, duree / 4))
    return sortie * enveloppe[:, None] / (len(freqs) * 4)


def _pince(f: float, duree: float = 0.7, brillance: float = 0.5) -> np.ndarray:
    """Note pincée, entre le piano et la harpe."""
    t = _temps(duree)
    son = sum(np.sin(2 * np.pi * f * k * t * (1 + 0.0004 * k * k)) * np.exp(-t * (3 + 2.2 * k)) / k ** (1.7 - brillance)
              for k in range(1, 8) if f * k < 10000)
    return son * np.minimum(1, t / 0.003)


def _basse(f: float, duree: float) -> np.ndarray:
    t = _temps(duree)
    son = np.sin(2 * np.pi * f * t) + 0.45 * np.sin(4 * np.pi * f * t) + 0.22 * np.sin(6 * np.pi * f * t)
    return np.tanh(son * 1.3) * np.minimum(1, t / 0.006) * np.minimum(1, (duree - t) / 0.03) * np.exp(-t * 1.2)


def _charley(graine: int, duree: float = 0.05) -> np.ndarray:
    t = _temps(duree)
    return filtrer(_bruit(len(t), graine), 6500, 15000, 3) * np.exp(-t / (duree * 0.28))


def _claque(graine: int) -> np.ndarray:
    t = _temps(0.22)
    enveloppe = sum(np.where(t >= a, np.exp(-np.maximum(0, t - a) / c), 0) for a, c in ((0, .006), (.011, .006), (.022, .055)))
    return filtrer(_bruit(len(t), graine), 900, 4800, 2) * enveloppe


AMBIANCES = {
    "energique": {"grave": -3, "aigu": 6, "tempo": 122, "accords": [("la", "do", "mi"), ("fa", "la", "do"), ("do", "mi", "sol"), ("sol", "si", "re")], "but": "rythme rapide, démonstration, humour"},
    "inspirant": {"grave": -4, "aigu": 6, "tempo": 96, "accords": [("do", "mi", "sol"), ("sol", "si", "re"), ("la", "do", "mi"), ("fa", "la", "do")], "but": "espoir, transformation, belle fin"},
    "chill": {"grave": -4, "aigu": 6, "tempo": 82, "accords": [("fa", "la", "do", "mi"), ("mi", "sol", "si", "re"), ("re", "fa", "la", "do"), ("do", "mi", "sol", "si")], "but": "quotidien, conversation, décalage"},
    "suspense": {"grave": -11, "aigu": 7, "tempo": 72, "accords": [("re", "fa", "la"), ("re", "fa", "la"), ("sib", "re", "fa"), ("do#", "mi", "la")], "but": "mystère, menace, attente"},
}


def musique(ambiance: str, duree: float, envolee: float | None = None) -> np.ndarray:
    """Morceau de la durée exacte de la vidéo.

    « envolee » est l'instant où l'intensité monte : l'entrée du rythme, à caler sur la bascule
    de l'histoire. Avant elle, la musique reste retenue.
    """
    if ambiance not in AMBIANCES:
        raise ErreurStudio(f"Ambiance « {ambiance} » inconnue. Ambiances : {', '.join(AMBIANCES)}.")
    r = AMBIANCES[ambiance]
    temps = 60 / r["tempo"]
    mesure = 4 * temps
    if envolee is None:
        envolee = min(mesure * 2, duree * 0.25)
    # Le premier temps d'une mesure tombe exactement sur l'envolée.
    depart = envolee % mesure - mesure
    toile = np.zeros((int((duree + 0.05) * FE), 2))
    sec = np.zeros((len(toile), 2))
    mesures = int((duree - depart) / mesure) + 1
    for m in range(mesures):
        a = depart + m * mesure
        accord = r["accords"][m % len(r["accords"])]
        plein = a >= envolee - 0.01
        progres = min(1.0, max(0.0, a) / max(duree, 1))
        octaves = [3 if NOTES[n] >= NOTES[accord[0]] else 4 for n in accord]
        freqs = [_hz(n, o) for n, o in zip(accord, octaves)]
        fond = _hz(accord[0], 2)

        def mettre(couche, son, quand, gain, pan=0.0):
            if quand < 0:
                debut = int(-quand * FE)
                son, quand = son[debut:], 0.0
            if len(son) and quand < duree:
                stereo = son if son.ndim == 2 else np.column_stack([son * (1 - max(0, pan)), son * (1 + min(0, pan))])
                _poser(couche, stereo, quand, gain)

        g = m * 97
        if ambiance == "suspense":
            tension = 0.55 + 0.45 * progres
            mettre(toile, _nappe([fond, fond * 1.5, *freqs[:2]], mesure + 0.6, 0.6, g), a, 1.1 * tension)
            aigus = [freqs[0] * 4, freqs[1] * 4 * (2 ** (-1 / 12) if m % 4 == 3 else 1)]
            tremolo = _nappe(aigus, mesure + 0.6, 0.1, g + 1)
            t = np.arange(len(tremolo)) / FE
            mettre(toile, tremolo * (0.6 + 0.4 * np.sin(2 * np.pi * (5 + 3 * progres) * t))[:, None], a, 0.16 * tension)
            pas = temps / 2 if plein else temps
            for i in range(int(round(mesure / pas))):
                fort = 1.0 if i % 4 == 0 else 0.55
                mettre(sec, np.tanh(_coup(110, 52, 0.26, 0.03) * 2.2), a + i * pas, 0.42 * fort * (1.15 if plein else 0.7))
                if plein:
                    mettre(sec, _charley(g + i, 0.035), a + (i + 0.5) * pas, 0.1, 0.3)
            if m % 2 == 0:
                mettre(toile, _pince(freqs[-1] * 4, 1.8, 0.2), a + temps * 1.5, 0.3, -0.4)
                mettre(toile, _pince(freqs[1] * 4, 1.8, 0.2), a + temps * 2.5, 0.22, 0.4)
        else:
            vif = {"energique": 0.75, "inspirant": 0.45, "chill": 0.3}[ambiance]
            mettre(toile, _nappe(freqs, mesure + 0.4, vif, g), a, 0.8 if plein else 0.6)
            motif = {"energique": (0, .5, 1, 1.5, 2, 2.5, 3, 3.5), "inspirant": (0, .5, 1, 2, 2.5, 3), "chill": (0, 1.5, 2.66)}[ambiance]
            for i, b in enumerate(motif):
                note = freqs[(i * 2 + m) % len(freqs)] * (4 if i % 3 == 2 else 2)
                mettre(toile, _pince(note, 0.9, vif), a + b * temps, 0.34 if plein else 0.26, 0.45 * (-1) ** i)
            if plein:
                coups = {"energique": (0, 1, 2, 3), "inspirant": (0, 2), "chill": (0, 2.33)}[ambiance]
                for b in coups:
                    mettre(sec, _coup(150, 50, 0.3, 0.035), a + b * temps, 0.62 if ambiance != "chill" else 0.5)
                for b in (1, 3):
                    mettre(sec, _claque(g + b), a + b * temps, {"energique": 0.32, "inspirant": 0.16, "chill": 0.18}[ambiance])
                division = 0.5
                for i in range(int(4 / division)):
                    swing = 0.16 if ambiance == "chill" and i % 2 else 0
                    mettre(sec, _charley(g + i), a + (i * division + swing) * temps, 0.13 if i % 2 else 0.08, 0.35)
                lignes = {"energique": (0, .5, 1.5, 2, 2.5, 3.5), "inspirant": (0, 2), "chill": (0, 1.66)}[ambiance]
                for b in lignes:
                    mettre(sec, _basse(fond, temps * (0.45 if ambiance == "energique" else 1.5)), a + b * temps, 0.36)
    mixe = reverberer(toile, 1.8, 0.3)[: len(toile)] + sec
    if envolee > 1.2 and envolee < duree - 1:
        souffle = bruitage("montee", min(1.8, envolee * 0.6))
        _poser(mixe, souffle, envolee - len(souffle) / FE, 0.22)
        choc = bruitage("impact")
        _poser(mixe, choc, envolee, 0.4 if ambiance == "suspense" else 0.25)
    n = int(min(1.2, duree * 0.1) * FE)  # sortie en douceur sur la dernière image
    mixe[-n:] *= np.linspace(1, 0, n)[:, None] ** 1.5
    mixe = _egaliser(mixe, r["grave"], r["aigu"])
    mixe = np.tanh(mixe / np.abs(mixe).max() * 1.25)
    return (mixe / np.abs(mixe).max() * 0.7).astype(np.float32)[: int(duree * FE)]
