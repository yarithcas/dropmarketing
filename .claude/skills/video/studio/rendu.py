"""Le montage devient des images : minutage, cadrages, mouvements, transitions, textes, puis MP4."""
from __future__ import annotations

import functools
import math
import multiprocessing
import os
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageOps

from . import vote
from .commun import (
    EXT_IMAGES, EXT_VIDEOS, FORMATS, ICONES, MARGES, ErreurStudio, charger_charte, couleur, executer,
    fusionner, lire_json, lire_reglages, sonder, trouver_projet, verifier_cles,
)
from .paroles import MotDit, aligner, duree_estimee, grouper, lire_mots, minuter_voix, mots_de, repartir
from .texte import Sprite, Style, dessiner, dessiner_logo

RESPIRATION = 0.25        # silence laissé après la voix d'une scène, en secondes
QUEUE = 0.6               # image gardée après le dernier mot de la vidéo
INTENSITE = {"zoom-avant": 0.10, "zoom-arriere": 0.10}
INTENSITE_PAN = 0.14
DUREE_TRANSITION = {"fondu": 0.35, "zoom": 0.3, "flash": 0.24}


def adoucir(p: float) -> float:
    """Ralentit en arrivant (0 → 1)."""
    p = min(1.0, max(0.0, p))
    return 1 - (1 - p) ** 3


def degrade(taille: tuple[int, int], teintes: list[tuple]) -> Image.Image:
    """Dégradé vertical, avec un grain d'un niveau pour éviter les bandes visibles après compression."""
    l, h = taille
    t = np.linspace(0, 1, h)[:, None, None]
    a, b = (np.array(c, dtype=np.float32) for c in (teintes[0], teintes[-1]))
    plan = np.broadcast_to(a + (b - a) * t, (h, l, 3))
    grain = np.random.default_rng(1).uniform(-0.6, 0.6, (h, l, 1))
    return Image.fromarray(np.clip(plan + grain + 0.5, 0, 255).astype(np.uint8), "RGB")


# --------------------------------------------------------------------------- sources

class SourceImage:
    """Photo ou illustration, chargée une fois."""

    def __init__(self, chemin: Path, fond: tuple):
        image = ImageOps.exif_transpose(Image.open(chemin))
        if image.mode in ("RGBA", "LA", "P", "PA"):
            image = image.convert("RGBA")
            plein = Image.new("RGBA", image.size, (*fond, 255))
            image = Image.alpha_composite(plein, image)
        self.pleine = image.convert("RGB")
        self.l, self.h = self.pleine.size

    def lire(self, _n: int) -> Image.Image:
        return self.pleine


class SourceVideo:
    """Images d'une vidéo, lues en continu par ffmpeg à la cadence du montage."""

    def __init__(self, chemin: Path, debut: float, vitesse: float, ips: float, infos: dict, taille: tuple[int, int]):
        self.chemin, self.debut, self.vitesse, self.ips = chemin, debut, vitesse, ips
        self.l, self.h = taille
        self.transfert = infos["video"]["transfert"]
        self.processus: subprocess.Popen | None = None
        self.position = -1
        self.derniere: Image.Image | None = None

    def _ouvrir(self, n: int) -> None:
        self.fermer()
        filtres = [f"setpts=(PTS-STARTPTS)/{self.vitesse:.6f}", f"fps={self.ips}"]
        if self.transfert in ("arib-std-b67", "smpte2084"):  # téléphone en HDR : ramené en couleurs normales
            filtres += ["zscale=t=linear:npl=100", "format=gbrpf32le", "tonemap=hable:desat=0",
                        "zscale=p=bt709:t=bt709:m=bt709:r=tv", "format=yuv420p"]
        filtres += [f"scale={self.l}:{self.h}:flags=bicubic:in_color_matrix=auto:out_range=pc", "format=rgb24"]
        depart = self.debut + n / self.ips * self.vitesse
        self.processus = subprocess.Popen(
            ["ffmpeg", "-v", "error", "-nostdin", "-ss", f"{depart:.4f}", "-i", str(self.chemin), "-an", "-sn",
             "-vf", ",".join(filtres), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=self.l * self.h * 3,
        )
        self.position = n - 1

    def lire(self, n: int) -> Image.Image:
        if self.processus is None or n < self.position or n > self.position + 90:
            self._ouvrir(n)
        while self.position < n:
            brut = self.processus.stdout.read(self.l * self.h * 3)
            if len(brut) < self.l * self.h * 3:  # source épuisée : on garde la dernière image
                self.position = n
                break
            self.derniere = Image.frombuffer("RGB", (self.l, self.h), brut)
            self.position += 1
        if self.derniere is None:
            if n > 0:  # rien après ce point : on relit la fin de la source jusqu'à sa dernière image
                duree = sonder(self.chemin)["video"]["duree"]
                self.debut, garde = max(0.0, duree - 0.3), self.debut
                self._ouvrir(0)
                self.debut = garde
                while len(brut := self.processus.stdout.read(self.l * self.h * 3)) == self.l * self.h * 3:
                    self.derniere = Image.frombuffer("RGB", (self.l, self.h), brut)
                self.position = n
                if self.derniere is not None:
                    return self.derniere
            raise ErreurStudio(f"Aucune image lisible dans {self.chemin.name} à partir de {self.debut:.2f} s.")
        return self.derniere

    def fermer(self) -> None:
        if self.processus:
            self.processus.stdout.close()
            self.processus.kill()
            self.processus.wait()
            self.processus = None


# --------------------------------------------------------------------------- éléments du montage

@dataclass
class Scene:
    id: str
    d: dict
    genre: str                       # image, video ou fond
    source: Path | None
    debut: int = 0                   # en images
    images: int = 0
    mots: list[MotDit] = field(default_factory=list)   # minutés sur la vidéo finale
    voix: Path | None = None
    debut_voix: float = 0.0
    lecteur: object = None
    fond: Image.Image | None = None
    fenetre: tuple[int, int, int, int] = (0, 0, 0, 0)
    masque: Image.Image | None = None
    echelle: float = 1.0             # pixels de sortie par pixel de source (> 1 : agrandi)


@dataclass
class Calque:
    id: str
    d: dict
    genre: str                       # texte ou image
    debut: int
    fin: int
    x: float                         # centre
    y: float
    sprite: Sprite
    style: Style | None = None
    largeur: float = 0.0
    caracteres: int = 0
    jauge: tuple | None = None       # couleur d'une barre de temps qui se vide

    @property
    def boite(self) -> tuple[float, float, float, float]:
        s = self.sprite
        return self.x - s.l / 2, self.y - s.h / 2, self.x + s.l / 2, self.y + s.h / 2


class Montage:
    """Un montage.json prêt à être rendu : tout est placé dans le temps et dans l'image."""

    def __init__(self, projet: str | Path, variante: str | None = None, format: str | None = None,
                 echelle: float = 1.0):
        self.fichier = trouver_projet(str(projet))
        self.dossier = self.fichier.parent
        d = lire_json(self.fichier)
        verifier_cles(d, "montage", self.fichier.name)
        variantes = d.pop("variantes", {})
        if variante:
            if variante not in variantes:
                raise ErreurStudio(f"Variante « {variante} » inconnue. Variantes : {', '.join(variantes) or 'aucune'}.")
            d = fusionner(d, variantes[variante], variante)
            verifier_cles(d, "montage", f"variante {variante}")
        self.d, self.variante, self.variantes = d, variante, list(variantes)
        self.format = format or d.get("format", "9:16")
        if self.format not in FORMATS:
            raise ErreurStudio(f"Format « {self.format} » inconnu. Formats : {', '.join(FORMATS)}.")
        self.ips = float(d.get("ips", 30))
        if not 12 <= self.ips <= 60:
            raise ErreurStudio(f"« ips » vaut {self.ips:g} : choisir entre 12 et 60 (30 en général).")
        l, h = FORMATS[self.format]
        self.l, self.h = (int(round(v * echelle / 2)) * 2 for v in (l, h))
        self.k = self.l / l                               # réduction du brouillon
        self.u = min(self.l, self.h) / 1080
        self.charte = charger_charte(d.get("charte"), self.dossier)
        self.reglages = lire_reglages(self.dossier.parent)
        self.avertissements: list[str] = []
        self._scenes()
        self._minuter()
        self.duree = self.images / self.ips
        for s in self.scenes:
            self._cadrer(s)
        self.votes: list[tuple[int, int, dict]] = []
        self.calques = self._calques() + self._voter()
        self.mots = self._mots()
        self._preparer_sous_titres()

    # ------------------------------------------------------------------ lecture

    def chemin(self, nom: str, ou: str) -> Path:
        for piste in (self.dossier / nom, self.dossier.parent / nom, self.fichier.parents[2] / nom):
            if piste.is_file():
                return piste
        raise ErreurStudio(f"{ou} : fichier introuvable « {nom} » (cherché depuis {self.dossier}).")

    def _scenes(self) -> None:
        if not self.d.get("scenes"):
            raise ErreurStudio("Le montage n'a aucune scène.")
        self.scenes: list[Scene] = []
        for i, d in enumerate(self.d["scenes"]):
            ident = d.get("id") or f"scène {i + 1}" if isinstance(d, dict) else f"scène {i + 1}"
            verifier_cles(d, "scene", ident)
            if any(s.id == ident for s in self.scenes):
                raise ErreurStudio(f"Deux scènes portent l'id « {ident} ».")
            source = self.chemin(d["source"], ident) if d.get("source") else None
            genre = "fond"
            if source:
                ext = source.suffix.lower()
                genre = "image" if ext in EXT_IMAGES else "video" if ext in EXT_VIDEOS else ""
                if not genre:
                    raise ErreurStudio(f"{ident} : « {source.name} » n'est ni une image ni une vidéo reconnue.")
                if genre == "video" and not sonder(source)["video"]:
                    raise ErreurStudio(f"{ident} : « {source.name} » ne contient pas d'image.")
            for cle in ("duree", "vitesse"):
                if cle in d and d[cle] <= 0:
                    raise ErreurStudio(f"{ident} : « {cle} » doit être positif.")
            s = Scene(ident, d, genre, source)
            if d.get("voix"):
                s.voix = self.chemin(d["voix"], ident)
            self.scenes.append(s)

    def pistes_voix(self) -> list[tuple[Path, float, dict]]:
        """Voix posées sur toute la vidéo (« audio.voix ») : fichier, début en secondes, réglages."""
        voix = self.d.get("audio", {}).get("voix") or []
        pistes = []
        for i, v in enumerate(voix if isinstance(voix, list) else [voix]):
            verifier_cles(v, "voix", f"audio.voix {i + 1}")
            if not v.get("fichier"):
                raise ErreurStudio(f"audio.voix {i + 1} : « fichier » manque.")
            pistes.append((self.chemin(v["fichier"], "audio.voix"), float(v.get("debut", 0)), v))
        return pistes

    # ------------------------------------------------------------------ minutage

    def _duree_seule(self, s: Scene) -> float:
        """Durée d'une scène qui ne dépend pas d'une voix globale."""
        if s.voix:
            avant, apres = float(s.d.get("avant", 0)), float(s.d.get("apres", RESPIRATION))
            mots = minuter_voix(s.voix, s.d.get("paroles"))
            fin = mots[-1].fin if mots else sonder(s.voix)["duree"]
            return max(float(s.d.get("duree", 0)), avant + fin + apres)
        if "duree" in s.d:
            return float(s.d["duree"])
        if s.genre == "video":
            infos = sonder(s.source)["video"]
            reste = infos["duree"] - float(s.d.get("debut", 0))
            if reste <= 0:
                raise ErreurStudio(f"{s.id} : « debut » dépasse la fin de {s.source.name} ({infos['duree']:.1f} s).")
            return reste / float(s.d.get("vitesse", 1))
        if s.d.get("paroles"):
            return duree_estimee(s.d["paroles"]) + RESPIRATION
        return 2.5

    def _minuter(self) -> None:
        """Place chaque scène, en images entières.

        Une voix globale transcrite commande : chaque scène démarre sur son premier mot. Les plans muets
        et ceux qui ont leur propre voix se logent dans ses silences, ou après sa fin. Sans voix globale,
        les scènes s'enchaînent, chacune avec sa durée, sa propre voix ou une estimation.
        """
        self.mots_globaux: list[MotDit] = []
        entendus: list[MotDit] = []
        pistes = self.pistes_voix()
        for fichier, debut, _ in pistes:
            mots = lire_mots(fichier)
            if mots is None:
                self.avertissements.append(
                    f"{fichier.name} n'est pas transcrit : lancer « transcrire » pour caler les scènes et les sous-titres."
                )
            for m in mots or []:
                entendus.append(MotDit(m.mot, m.debut + debut, m.fin + debut))
        entendus.sort(key=lambda m: m.debut)
        parlantes = [s for s in self.scenes if s.d.get("paroles") and not s.voix]
        ancrees = bool(entendus and parlantes)

        departs = [0.0]
        if ancrees:
            par_scene = [mots_de(s.d["paroles"]) for s in parlantes]
            tous = aligner([m for mots in par_scene for m in mots], entendus, "la voix")
            i, ancres = 0, {}
            for s, mots in zip(parlantes, par_scene):
                s.mots = tous[i:i + len(mots)]
                ancres[s.id] = s.mots[0].debut
                i += len(mots)
                if "duree" in s.d and s is not self.scenes[-1]:
                    self.avertissements.append(f"{s.id} a « paroles » et « duree » : la voix décide de la durée.")
            self.mots_globaux = tous
            fin_voix = tous[-1].fin
            departs = [0.0] * len(self.scenes)
            muettes: list[int] = []  # sans mots dans la voix globale : muettes, ou avec leur propre voix
            derniere = None
            for i, s in enumerate(self.scenes):
                if s.id not in ancres:
                    muettes.append(i)
                    continue
                depart = 0.0 if derniere is None and not muettes else max(0.0, ancres[s.id] - 0.06)
                # Les plans muets se logent juste avant la scène parlée suivante.
                for j in reversed(muettes):
                    depart_j = (departs[j + 1] if j + 1 < i else depart) - self._duree_seule(self.scenes[j])
                    departs[j] = depart_j
                if muettes and derniere is None:
                    if departs[0] < -0.05 and any(self.scenes[j].voix for j in muettes):
                        raise ErreurStudio(f"La voix propre aux scènes placées avant {s.id} est plus longue que le silence du début : "
                                           f"faire démarrer « audio.voix » {-departs[0]:.1f} s plus tard, avec « debut ».")
                    departs[0] = 0.0
                elif muettes and departs[muettes[0]] < departs[derniere] + 0.2:
                    noms = ", ".join(self.scenes[j].id for j in muettes)
                    raise ErreurStudio(
                        f"Pas assez de silence dans la voix pour loger {noms} avant {s.id} : raccourcir « duree », "
                        "donner des « paroles » à ces scènes, ou laisser une pause dans la voix."
                    )
                departs[i] = depart
                derniere, muettes = i, []
            t = fin_voix + (QUEUE if not muettes else RESPIRATION)
            for j in muettes:
                departs[j] = t
                t += self._duree_seule(self.scenes[j])
            if not muettes and "duree" in self.scenes[-1].d:
                t = max(t, departs[-1] + float(self.scenes[-1].d["duree"]))
            departs.append(t)
        else:
            for s in self.scenes:
                departs.append(departs[-1] + self._duree_seule(s))
            if pistes and not entendus:
                fin = max(d + sonder(f)["duree"] for f, d, _ in pistes)
                if fin > departs[-1] + 0.05:
                    self.avertissements.append(f"La voix finit à {fin:.1f} s mais la vidéo à {departs[-1]:.1f} s : elle est coupée.")

        reperes = [round(t * self.ips) for t in departs]
        for s, a, b in zip(self.scenes, reperes, reperes[1:]):
            if b - a < max(2, round(0.12 * self.ips)):
                raise ErreurStudio(f"{s.id} ne dure que {(b - a) / self.ips:.2f} s : trop court pour être vu.")
            s.debut, s.images = a, b - a
        self.images = reperes[-1]
        for s in self.scenes:
            t0 = s.debut / self.ips
            if s.voix:
                s.debut_voix = t0 + float(s.d.get("avant", 0))
                s.mots = [MotDit(m.mot, m.debut + s.debut_voix, m.fin + s.debut_voix)
                          for m in minuter_voix(s.voix, s.d.get("paroles"))]
            elif s.d.get("garder_son") == "voix" and s.genre == "video":
                a, v = float(s.d.get("debut", 0)), float(s.d.get("vitesse", 1))
                mots = lire_mots(s.source)
                if mots is None:
                    self.avertissements.append(f"{s.source.name} n'est pas transcrit : pas de sous-titres pour {s.id}.")
                s.mots = [MotDit(m.mot, t0 + (m.debut - a) / v, t0 + (m.fin - a) / v) for m in mots or []
                          if m.debut >= a - 0.05 and t0 + (m.fin - a) / v <= t0 + s.images / self.ips + 0.15]
            elif s.d.get("paroles") and not ancrees:
                s.mots = repartir(s.d["paroles"], t0, t0 + min(s.images / self.ips - 0.1, duree_estimee(s.d["paroles"])))

    def scene_a(self, n: int) -> int:
        for i, s in enumerate(self.scenes):
            if n < s.debut + s.images:
                return i
        return len(self.scenes) - 1

    # ------------------------------------------------------------------ cadrage

    def _fond(self, s: Scene) -> Image.Image:
        voulu = s.d.get("fond", self.charte["couleurs"].get("fond", "clair"))
        teintes = [couleur(c, self.charte) for c in (voulu if isinstance(voulu, list) else [voulu])]
        if isinstance(voulu, str) and isinstance(self.charte["couleurs"].get(voulu), list):
            teintes = [couleur(c, self.charte) for c in self.charte["couleurs"][voulu]]
        return degrade((self.l, self.h), teintes)

    def _cadrer(self, s: Scene) -> None:
        d = s.d
        if s.genre == "fond":
            s.fond = self._assombrir(self._fond(s), d)
            return
        if s.genre == "video":
            infos = sonder(s.source)
            sl, sh = infos["video"]["largeur"], infos["video"]["hauteur"]
        else:
            uni = couleur(d["fond"] if isinstance(d.get("fond"), str) else "clair", self.charte)
            s.lecteur = SourceImage(s.source, uni)
            sl, sh = s.lecteur.l, s.lecteur.h
        cadrage = d.get("cadrage", "remplir")
        marge = d.get("largeur", 0.86 if cadrage == "carte" else 1.0)
        if not 0.1 <= marge <= 1:
            raise ErreurStudio(f"{s.id} : « largeur » va de 0.1 à 1 (part de la largeur de l'image).")
        if cadrage == "remplir":
            s.fenetre = (0, 0, self.l, self.h)
        else:
            l = self.l * marge
            h = l * sh / sl
            if h > self.h * 0.9 and cadrage == "carte" or h > self.h:
                h = self.h * (0.9 if cadrage == "carte" else 1)
                l = h * sl / sh
            l, h = round(l / 2) * 2, round(h / 2) * 2
            haut, _, bas, _ = (m * self.k for m in MARGES[self.format])
            y = {"haut": haut, "centre": (self.h - h) / 2, "bas": self.h - bas - h}[d.get("position", "centre")]
            s.fenetre = (round((self.l - l) / 2), round(min(max(0, y), self.h - h)), l, h)
        x, y, l, h = s.fenetre
        zoom = 1 + self._amplitude(d)
        s.echelle = max(l / sl, h / sh) * zoom / self.k

        if s.genre == "video":
            reduction = min(1.0, max(l / sl, h / sh) * zoom)
            taille = tuple(max(2, math.ceil(v * reduction / 2) * 2) for v in (sl, sh))
            s.lecteur = SourceVideo(s.source, float(d.get("debut", 0)), float(d.get("vitesse", 1)), self.ips, infos, taille)
            fin = float(d.get("debut", 0)) + s.images / self.ips * float(d.get("vitesse", 1))
            if fin > infos["video"]["duree"] + 0.1:
                self.avertissements.append(
                    f"{s.id} : {s.source.name} s'arrête {fin - infos['video']['duree']:.1f} s trop tôt, "
                    "la dernière image reste figée. Raccourcir la scène ou la ralentir (« vitesse »)."
                )
        elif s.genre == "image":
            s.lecteur.pleine = self._etalonner(s.lecteur.pleine, d)

        if cadrage == "flou" and s.genre == "image":
            s.fond = self._flouter(s.lecteur.pleine)
        elif cadrage in ("carte", "entier"):
            s.fond = self._assombrir(self._fond(s), d)
            if cadrage == "carte":
                rayon = round(36 * self.u)
                s.masque = Image.new("L", (l * 2, h * 2), 0)
                ImageDraw.Draw(s.masque).rounded_rectangle((0, 0, l * 2 - 1, h * 2 - 1), rayon * 2, fill=255)
                s.masque = s.masque.resize((l, h), Image.LANCZOS)
                ombre = Image.new("L", (self.l, self.h), 0)
                ImageDraw.Draw(ombre).rounded_rectangle((x, y + 18 * self.u, x + l, y + h + 18 * self.u), rayon, fill=70)
                s.fond = Image.composite(Image.new("RGB", (self.l, self.h), (0, 0, 0)), s.fond,
                                         ombre.filter(ImageFilter.GaussianBlur(26 * self.u)))

    def _amplitude(self, d: dict) -> float:
        mouvement = d.get("mouvement", "fixe")
        if mouvement == "fixe":
            return 0.0
        intensite = d.get("intensite", INTENSITE.get(mouvement, INTENSITE_PAN))
        if not 0 < intensite <= 1:
            raise ErreurStudio("« intensite » va de 0 à 1 (0.1 = agrandir de 10 %).")
        return float(intensite)

    @staticmethod
    def _etalonner(image: Image.Image, d: dict) -> Image.Image:
        for cle, outil in (("luminosite", ImageEnhance.Brightness), ("contraste", ImageEnhance.Contrast),
                           ("saturation", ImageEnhance.Color)):
            if d.get(cle, 1) != 1:
                image = outil(image).enhance(float(d[cle]))
        return image

    @staticmethod
    def _assombrir(image: Image.Image, d: dict) -> Image.Image:
        a = float(d.get("assombrir", 0))
        return image.point([round(v * (1 - a)) for v in range(256)] * 3) if a else image

    def _flouter(self, image: Image.Image) -> Image.Image:
        petit = ImageOps.fit(image, (max(8, self.l // 12), max(8, self.h // 12)), Image.BILINEAR)
        petit = petit.filter(ImageFilter.GaussianBlur(5))
        return ImageEnhance.Brightness(petit.resize((self.l, self.h), Image.BICUBIC)).enhance(0.62)

    def _boite(self, s: Scene, image: Image.Image, n: int) -> tuple[float, float, float, float]:
        """Zone de la source visible à l'image n de la scène, au dixième de pixel près."""
        _, _, l, h = s.fenetre
        d, amplitude = s.d, self._amplitude(s.d)
        p = n / max(1, s.images - 1)
        mouvement = d.get("mouvement", "fixe")
        zoom = 1 + amplitude * {"zoom-avant": p, "zoom-arriere": 1 - p}.get(mouvement, 1.0 if amplitude else 0.0)
        serre = d.get("zoom", 1)
        if not 1 <= serre <= 3:
            raise ErreurStudio("« zoom » va de 1 (image entière) à 3 (très serré).")
        zoom = max(1.0, zoom) * serre
        base = max(l / image.width, h / image.height)
        bl, bh = l / (base * zoom), h / (base * zoom)
        cx, cy = d.get("centre", [0.5, 0.5])
        x, y = cx * image.width - bl / 2, cy * image.height - bh / 2
        if mouvement.startswith("pan-"):
            # Le panoramique traverse toute la marge dégagée par l'agrandissement.
            q = min(1.0, p)
            if mouvement in ("pan-gauche", "pan-droite"):
                course = image.width - bl
                course_utile = min(course, bl * max(amplitude, 0.12) * 1.5)
                milieu = min(max(x, course_utile / 2), course - course_utile / 2) if course > course_utile else course / 2
                x = milieu + course_utile * ((q - 0.5) if mouvement == "pan-droite" else (0.5 - q))
            else:
                course = image.height - bh
                course_utile = min(course, bh * max(amplitude, 0.12) * 1.5)
                milieu = min(max(y, course_utile / 2), course - course_utile / 2) if course > course_utile else course / 2
                y = milieu + course_utile * ((q - 0.5) if mouvement == "pan-bas" else (0.5 - q))
        x = min(max(0.0, x), image.width - bl)
        y = min(max(0.0, y), image.height - bh)
        return x, y, min(image.width, x + bl), min(image.height, y + bh)

    def image_scene(self, i: int, n: int) -> Image.Image:
        """Image n (depuis le début de la scène i), sans les textes."""
        s = self.scenes[i]
        if s.genre == "fond":
            return s.fond.copy()
        source = s.lecteur.lire(n)
        if s.genre == "video":
            source = self._etalonner(source, s.d)
        x, y, l, h = s.fenetre
        vue = source.resize((l, h), Image.BICUBIC, box=self._boite(s, source, n), reducing_gap=2.0)
        if s.d.get("cadrage", "remplir") not in ("carte", "entier"):
            vue = self._assombrir(vue, s.d)
        if (l, h) == (self.l, self.h) and s.masque is None:
            return vue
        toile = s.fond.copy() if s.fond else self._flouter(source)
        toile.paste(vue, (x, y), s.masque)
        return toile

    # ------------------------------------------------------------------ transitions

    def images_transition(self, i: int) -> int:
        if i == 0:
            return 0
        s = self.scenes[i]
        genre = s.d.get("transition", "coupe")
        if genre == "coupe":
            return 0
        n = round(float(s.d.get("duree_transition", DUREE_TRANSITION.get(genre, 0.3))) * self.ips)
        return max(0, min(n, s.images - 2))

    def _transition(self, avant: Image.Image, apres: Image.Image, genre: str, p: float) -> Image.Image:
        if genre == "fondu":
            return Image.blend(avant, apres, p)
        if genre == "flash":
            blanc = Image.new("RGB", avant.size, (255, 255, 255))
            return Image.blend(avant, blanc, p * 2) if p < 0.5 else Image.blend(blanc, apres, (p - 0.5) * 2)
        if genre == "zoom":
            def agrandir(image, z):
                l, h = self.l / z, self.h / z
                return image.resize(image.size, Image.BILINEAR,
                                    box=((self.l - l) / 2, (self.h - h) / 2, (self.l + l) / 2, (self.h + h) / 2))
            q = adoucir(p)
            return Image.blend(agrandir(avant, 1 + 0.35 * q), agrandir(apres, 1.35 - 0.35 * q), q)
        q = adoucir(p)
        dx, dy = {"glisse-gauche": (-1, 0), "glisse-droite": (1, 0), "glisse-haut": (0, -1), "glisse-bas": (0, 1)}[genre]
        toile = Image.new("RGB", avant.size)
        x, y = round(dx * q * self.l), round(dy * q * self.h)
        toile.paste(avant, (x, y))
        toile.paste(apres, (x - dx * self.l, y - dy * self.h))
        return toile

    # ------------------------------------------------------------------ textes et images posés

    def instants(self, d: dict, ou: str) -> tuple[int, int]:
        """Première et dernière image d'un élément, d'après « scene » ou « debut » / « fin »."""
        if d.get("scene"):
            s = next((s for s in self.scenes if s.id == d["scene"]), None)
            if s is None:
                raise ErreurStudio(f"{ou} : scène « {d['scene']} » inconnue ({', '.join(x.id for x in self.scenes)}).")
            # Sans « decalage », l'élément attend que la transition d'entrée soit à moitié passée.
            attente = self.images_transition(self.scenes.index(s)) // 2 / self.ips
            debut = s.debut + round(float(d.get("decalage", attente)) * self.ips)
            fin = s.debut + s.images
            if "duree" in d:
                fin = debut + round(float(d["duree"]) * self.ips)
        else:
            debut = round(float(d.get("debut", 0)) * self.ips)
            fin = round(float(d["fin"]) * self.ips) if "fin" in d else self.images
            if "duree" in d:
                fin = debut + round(float(d["duree"]) * self.ips)
        fin = min(fin, self.images)
        if fin <= debut:
            raise ErreurStudio(f"{ou} : l'élément n'apparaît jamais (début {debut / self.ips:.2f} s, fin {fin / self.ips:.2f} s).")
        return debut, fin

    def _calques(self) -> list[Calque]:
        bruts = [("image", d) for d in self.d.get("images", [])] + [("texte", d) for d in self.d.get("textes", [])]
        noms = {}
        for i, (genre, d) in enumerate(bruts):
            ident = d.get("id") if isinstance(d, dict) else None
            ident = ident or f"{genre} {i + 1}"
            verifier_cles(d, genre, ident)
            if ident in noms:
                raise ErreurStudio(f"Deux éléments portent l'id « {ident} ».")
            noms[ident] = (genre, d)
        faits: dict[str, Calque] = {}

        def poser(ident: str, pile: tuple = ()) -> Calque:
            if ident in faits:
                return faits[ident]
            if ident in pile:
                raise ErreurStudio(f"« sous » tourne en rond : {' → '.join((*pile, ident))}.")
            if ident not in noms:
                raise ErreurStudio(f"« sous » vise l'élément « {ident} », qui n'existe pas.")
            genre, d = noms[ident]
            debut, fin = self.instants(d, ident)
            repere = poser(d["sous"], (*pile, ident)) if d.get("sous") else None
            faits[ident] = self._placer(ident, genre, d, debut, fin, repere)
            return faits[ident]

        return [poser(ident) for ident in noms]

    def _voter(self) -> list[Calque]:
        """Les écrans de vote. Leur texte est à l'image : les sous-titres se taisent pendant ce temps."""
        faits = []
        for d in vote.blocs(self.d.get("vote")):
            def creer(ident, genre, retouches, debut, fin, x, y, sprite, style):
                jauge = style.accent if genre == "temps" else None
                return Calque(ident, retouches, "vote", debut, fin, x, y, sprite, style, jauge=jauge)
            calques = vote.poser(self, d, creer)
            self.votes.append((min(c.debut for c in calques), max(c.fin for c in calques), d))
            faits += calques
        return faits

    def largeur_utile(self, y: float) -> float:
        """Largeur centrée qui ne passe ni sous les boutons de l'application, ni dans les marges."""
        _, droite, _, gauche = MARGES[self.format]
        l = FORMATS[self.format][0]
        libre = l - 2 * max(droite, gauche)
        if self.format in ICONES and y > ICONES[self.format][1] * self.k:
            libre = min(libre, 2 * (ICONES[self.format][0] - l / 2))
        return libre * self.k

    def _placer(self, ident: str, genre: str, d: dict, debut: int, fin: int, repere: Calque | None) -> Calque:
        haut, _, bas, _ = (m * self.k for m in MARGES[self.format])
        position = d.get("position", "centre" if genre == "texte" else "haut")
        estime = {"haut": haut, "centre": (haut + self.h - bas) / 2, "bas": self.h - bas}[position]
        if repere:
            estime = repere.boite[3]
        if "y" in d:
            estime = d["y"] * self.h
        for cle in ("x", "y", "largeur"):
            if cle in d and not 0 <= d[cle] <= 1:
                raise ErreurStudio(f"{ident} : « {cle} » va de 0 à 1 (part de la largeur ou de la hauteur de l'image).")
        maximum = self.largeur_utile(estime)
        style = None
        if genre == "texte":
            if not d.get("texte", "").strip():
                raise ErreurStudio(f"{ident} : « texte » est vide.")
            style = Style.depuis(d.get("style", "titre-clair"), self.charte, self.u, taille=d.get("taille"),
                                 couleur=d.get("couleur"), accent=d.get("accent"), fond=d.get("fond"),
                                 alignement=d.get("alignement"))
            largeur = d["largeur"] * self.l if "largeur" in d else maximum
            sprite = dessiner(d["texte"], style, largeur)
            if sprite.reduction < 0.8:
                self.avertissements.append(f"{ident} : texte réduit à {sprite.reduction:.0%} pour tenir. Raccourcir la phrase.")
        else:
            largeur = d["largeur"] * self.l if "largeur" in d else maximum * 0.5
            if d.get("logo"):
                sprite = dessiner_logo(self.charte, largeur)
            elif d.get("fichier"):
                image = ImageOps.exif_transpose(Image.open(self.chemin(d["fichier"], ident))).convert("RGBA")
                image = image.resize((round(largeur), max(1, round(image.height * largeur / image.width))), Image.LANCZOS)
                sprite = self._habiller(image, d)
            else:
                raise ErreurStudio(f"{ident} : donner « fichier » ou « logo »: true.")
        caracteres = sprite.caracteres
        if d.get("rotation"):
            l, h = sprite.l, sprite.h
            image = sprite.image
            cx, cy = sprite.dx + l / 2, sprite.dy + h / 2
            cote = int(2 * math.hypot(max(cx, image.width - cx), max(cy, image.height - cy))) + 4
            toile = Image.new("RGBA", (cote, cote), (0, 0, 0, 0))
            toile.alpha_composite(image, (round(cote / 2 - cx), round(cote / 2 - cy)))
            toile = toile.rotate(float(d["rotation"]), Image.BICUBIC)
            a = math.radians(abs(d["rotation"]))
            nl, nh = l * math.cos(a) + h * math.sin(a), l * math.sin(a) + h * math.cos(a)
            sprite = Sprite(toile, round(cote / 2 - nl / 2), round(cote / 2 - nh / 2), round(nl), round(nh), sprite.lignes, sprite.reduction)
        x = d["x"] * self.l if "x" in d else self.l / 2
        if "y" in d:
            y = d["y"] * self.h
        elif repere:
            y = repere.boite[3] + 26 * self.u + sprite.h / 2
        else:
            y = {"haut": haut + sprite.h / 2, "centre": (haut + self.h - bas) / 2, "bas": self.h - bas - sprite.h / 2}[position]
        if d.get("opacite", 1) < 1:
            sprite.image.putalpha(sprite.image.getchannel("A").point(lambda v: int(v * d["opacite"])))
        return Calque(ident, d, genre, debut, fin, x, y, sprite, style, largeur, caracteres)

    def _habiller(self, image: Image.Image, d: dict) -> Sprite:
        l, h = image.size
        if d.get("rayon"):
            masque = Image.new("L", (l * 2, h * 2), 0)
            ImageDraw.Draw(masque).rounded_rectangle((0, 0, l * 2 - 1, h * 2 - 1), d["rayon"] * self.u * 2, fill=255)
            alpha = np.minimum(np.asarray(image.getchannel("A")), np.asarray(masque.resize((l, h), Image.LANCZOS)))
            image.putalpha(Image.fromarray(alpha))
        if not d.get("ombre"):
            return Sprite(image, 0, 0, l, h)
        m = round(60 * self.u)
        toile = Image.new("RGBA", (l + 2 * m, h + 2 * m), (0, 0, 0, 0))
        alpha = Image.new("L", toile.size, 0)
        alpha.paste(image.getchannel("A"), (m, m + round(14 * self.u)))
        toile.putalpha(alpha.filter(ImageFilter.GaussianBlur(20 * self.u)).point(lambda v: int(v * 0.35)))
        toile.alpha_composite(image, (m, m))
        return Sprite(toile, m, m, l, h)

    def _poser(self, cadre: Image.Image, c: Calque, n: int) -> None:
        t, reste = (n - c.debut) / self.ips, (c.fin - n) / self.ips
        animation = c.d.get("animation", "pop" if c.genre == "texte" else "fondu")
        sprite, zoom, alpha, dx, dy = c.sprite, 1.0, 1.0, 0.0, 0.0
        if animation == "machine":
            vus = int(t * 28) + 1
            if vus < c.caracteres:
                sprite = _dessin_partiel(c.d["texte"], c.style, c.largeur, vus)
        elif animation != "aucune":
            p = min(1.0, t / 0.28)
            if c.debut == 0:  # l'accroche se lit dès la toute première image
                if animation == "pop" and p < 1:
                    zoom = 1.08 - 0.08 * adoucir(p)
            elif p < 1:
                alpha = min(1.0, t / 0.12 + 1 / (0.12 * self.ips)) if animation == "pop" else adoucir(p)
                if animation == "pop":
                    zoom = 0.7 + 0.3 * (1 + 2.2 * (p - 1) ** 3 + 1.2 * (p - 1) ** 2)
                elif animation != "fondu":
                    course = 90 * self.u * (1 - adoucir(p))
                    dx, dy = {"glisse-haut": (0, course), "glisse-bas": (0, -course),
                              "glisse-gauche": (course, 0), "glisse-droite": (-course, 0)}[animation]
        if c.d.get("sortie") == "fondu" and reste < 0.25:
            alpha *= reste / 0.25
        self._coller(cadre, sprite, c.x + dx, c.y + dy, zoom, alpha)
        if c.jauge:
            part = (c.fin - 1 - n) / max(1, c.fin - 1 - c.debut)
            self._coller(cadre, vote.remplissage(sprite.l, sprite.h, part, c.jauge), c.x, c.y, 1.0, alpha)

    @staticmethod
    def _coller(cadre: Image.Image, s: Sprite, cx: float, cy: float, zoom: float = 1.0, alpha: float = 1.0) -> None:
        image = s.image
        ax, ay = (s.dx + s.l / 2) * zoom, (s.dy + s.h / 2) * zoom
        if zoom != 1:
            image = image.resize((max(1, round(image.width * zoom)), max(1, round(image.height * zoom))), Image.BILINEAR)
        masque = image.getchannel("A")
        if alpha < 1:
            masque = masque.point([round(v * max(0.0, alpha)) for v in range(256)])
        cadre.paste(image, (round(cx - ax), round(cy - ay)), masque)

    # ------------------------------------------------------------------ sous-titres

    def _mots(self) -> list[MotDit]:
        """Tous les mots dits dans la vidéo, dans l'ordre."""
        reglages = self.d.get("sous_titres")
        if isinstance(reglages, dict) and reglages.get("mots") not in (None, "auto"):
            fichier = self.chemin(reglages["mots"], "sous_titres.mots")
            mots = [MotDit(m["mot"], m["debut"], m["fin"]) for m in lire_json(fichier)["mots"]]
        else:
            mots = [m for s in self.scenes for m in s.mots]
            if not mots:
                mots = [MotDit(m.mot, m.debut + d, m.fin + d) for f, d, _ in self.pistes_voix() for m in lire_mots(f) or []]
        return sorted((m for m in mots if m.debut < self.duree), key=lambda m: m.debut)

    def _preparer_sous_titres(self) -> None:
        self.groupes: list[tuple[int, int, list[MotDit]]] = []
        d = self.d.get("sous_titres", False)
        if not d:
            return
        d = {} if d is True else d
        verifier_cles(d, "sous_titres", "sous_titres")
        if not self.mots:
            self.avertissements.append("Sous-titres demandés, mais aucun mot minuté : remplir « paroles » ou transcrire la voix.")
            return
        self.st = d
        self.style_st = Style.depuis("sous-titres", self.charte, self.u, taille=d.get("taille"), couleur=d.get("couleur"),
                                     accent=d.get("accent"), majuscules=d.get("majuscules"))
        haut, _, bas, _ = (m * self.k for m in MARGES[self.format])
        hauteur = self.style_st.taille * 2.1
        y = {"haut": haut + hauteur / 2, "centre": (haut + self.h - bas) / 2, "bas": self.h - bas - hauteur / 2}
        self.y_st = d["y"] * self.h if "y" in d else y[d.get("position", "bas")]
        self.l_st = self.largeur_utile(self.y_st + hauteur / 2)
        signes = max(12, int(self.l_st / (self.style_st.taille * 0.55)))
        # Ils se taisent pendant un vote, et pendant les scènes ou les textes nommés dans « masquer ».
        coupures = [(debut, fin) for debut, fin, _ in self.votes]
        for nom in d.get("masquer", []):
            trouves = [(c.debut, c.fin) for c in self.calques if c.id == nom] + [(s.debut, s.debut + s.images) for s in self.scenes if s.id == nom]
            if not trouves:
                raise ErreurStudio(f"sous_titres.masquer : « {nom} » n'est ni une scène ni un texte.")
            coupures += trouves
        groupes = grouper(self.mots, d.get("mots_par_ecran", 3), min(22, signes + 6))
        for i, g in enumerate(groupes):
            fin = g[-1].fin + 0.3
            if i + 1 < len(groupes) and groupes[i + 1][0].debut < fin + 0.3:
                fin = groupes[i + 1][0].debut
            a, b = round(g[0].debut * self.ips), min(self.images, round(fin * self.ips))
            for debut, fin in coupures:
                b = a if debut <= a < fin else min(b, debut) if a < debut else b
            if b > a:
                self.groupes.append((a, b, g))

    def sprite_st(self, g: list[MotDit], actif: int | None) -> Sprite:
        texte = " ".join(m.mot.replace(" ", "\u00a0") for m in g)
        mode = self.st.get("surlignage", "couleur")
        return _dessin_sous_titre(texte, self.style_st, self.l_st, None if mode == "aucun" else actif, mode)

    def y_sous_titre(self, s: Sprite) -> float:
        """Une ligne reste à hauteur fixe ; un sous-titre plus haut se décale pour rester dans la zone visible."""
        if "y" in self.st:
            return self.y_st
        haut, _, bas, _ = (m * self.k for m in MARGES[self.format])
        return min(max(self.y_st, haut + s.h / 2), self.h - bas - s.h / 2)

    def _sous_titrer(self, cadre: Image.Image, n: int) -> None:
        for a, b, g in self.groupes:
            if a <= n < b:
                t = (n + 0.5) / self.ips
                actif = max([i for i, m in enumerate(g) if m.debut <= t], default=0)
                p = (n - a) / self.ips / 0.1
                sprite = self.sprite_st(g, actif)
                self._coller(cadre, sprite, self.l / 2, self.y_sous_titre(sprite), 1.0 if p >= 1 else 1.07 - 0.07 * p)
                return

    # ------------------------------------------------------------------ image finale

    def image(self, n: int, textes: bool = True) -> Image.Image:
        i = self.scene_a(n)
        s = self.scenes[i]
        local = n - s.debut
        cadre = self.image_scene(i, local)
        duree = self.images_transition(i)
        if local < duree:
            avant = self.image_scene(i - 1, n - self.scenes[i - 1].debut)
            cadre = self._transition(avant, cadre, s.d["transition"], (local + 1) / (duree + 1))
        if textes:
            for c in self.calques:
                if c.debut <= n < c.fin:
                    self._poser(cadre, c, n)
            self._sous_titrer(cadre, n)
        return cadre

    def fermer(self) -> None:
        for s in self.scenes:
            if isinstance(s.lecteur, SourceVideo):
                s.lecteur.fermer()


@functools.lru_cache(maxsize=64)
def _dessin_partiel(texte: str, style: Style, largeur: float, vus: int) -> Sprite:
    return dessiner(texte, style, largeur, visibles=vus)


@functools.lru_cache(maxsize=256)
def _dessin_sous_titre(texte: str, style: Style, largeur: float, actif: int | None, mode: str) -> Sprite:
    return dessiner(texte, style, largeur, actif=actif, surlignage=mode)


# --------------------------------------------------------------------------- encodage

_en_cours: Montage | None = None


def _encoder_morceau(tache: tuple[int, int, str, int, str]) -> str:
    a, b, sortie, crf, vitesse = tache
    m = _en_cours
    p = subprocess.Popen(
        ["ffmpeg", "-y", "-v", "error", "-nostdin", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{m.l}x{m.h}",
         "-r", f"{m.ips:g}", "-i", "-", "-vf", "scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p",
         "-c:v", "libx264", "-preset", vitesse, "-crf", str(crf), "-profile:v", "high", "-threads", "2",
         "-g", str(round(m.ips * 2)), "-bf", "2", "-color_primaries", "bt709", "-color_trc", "bt709",
         "-colorspace", "bt709", "-color_range", "tv", "-video_track_timescale", "90000", sortie],
        stdin=subprocess.PIPE, stderr=subprocess.PIPE,
    )
    try:
        for n in range(a, b):
            p.stdin.write(m.image(n).tobytes())
        p.stdin.close()
    except BrokenPipeError:
        pass
    finally:
        m.fermer()
    with p.stderr:
        erreur = p.stderr.read().decode("utf-8", "replace")
    if p.wait() != 0:
        raise ErreurStudio(f"Encodage interrompu : {erreur.strip()[-400:]}")
    return sortie


def encoder(m: Montage, sortie: Path, audio: Path | None, brouillon: bool = False) -> None:
    """Rend la vidéo en parallèle, assemble les morceaux et ajoute le son."""
    global _en_cours
    if not shutil.which("ffmpeg"):
        raise ErreurStudio("ffmpeg n'est pas installé (voir « diagnostic »).")
    sortie.parent.mkdir(parents=True, exist_ok=True)
    parallele = "fork" in multiprocessing.get_all_start_methods()
    coeurs = min(os.cpu_count() or 1, 8) if parallele else 1
    # Coupes de préférence sur un début de scène : une image clé y est utile.
    ideal, limites = m.images / coeurs, [0]
    debuts = [s.debut for s in m.scenes[1:]]
    for i in range(1, coeurs):
        cible = round(i * ideal)
        proche = min(debuts, key=lambda x: abs(x - cible), default=cible)
        cible = proche if abs(proche - cible) < ideal * 0.25 else cible
        if cible > limites[-1] + 5:
            limites.append(cible)
    limites.append(m.images)
    with tempfile.TemporaryDirectory(dir=sortie.parent, prefix=".rendu-") as tmp:
        taches = [(a, b, f"{tmp}/{i:03}.mp4", 28 if brouillon else 18, "veryfast" if brouillon else "medium")
                  for i, (a, b) in enumerate(zip(limites, limites[1:]))]
        _en_cours = m
        if len(taches) > 1:
            with multiprocessing.get_context("fork").Pool(len(taches)) as equipe:
                morceaux = equipe.map(_encoder_morceau, taches, chunksize=1)
        else:
            morceaux = [_encoder_morceau(t) for t in taches]
        liste = Path(tmp, "liste.txt")
        liste.write_text("".join(f"file '{Path(x).name}'\n" for x in morceaux), encoding="utf-8")
        final = Path(tmp, "final.mp4")
        commande = ["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", liste]
        if audio:
            commande += ["-i", audio, "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "192k", "-ar", "48000"]
        else:
            commande += ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "96k"]
        titre = str(m.d.get("titre", m.dossier.name))
        commande += ["-c:v", "copy", "-t", f"{m.duree:.4f}", "-movflags", "+faststart", "-metadata", f"title={titre}", final]
        executer(commande)
        os.replace(final, sortie)
