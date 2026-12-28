"""Socle du studio : formats, charte graphique, lecture et validation du montage."""
from __future__ import annotations

import copy
import difflib
import functools
import json
import subprocess
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[4]
VIDEOS = RACINE / "videos"
CACHE = Path.home() / ".cache/studio-video"  # outils et modèles gratuits, hors du projet

FORMATS = {
    "9:16": (1080, 1920),
    "4:5": (1080, 1350),
    "1:1": (1080, 1080),
    "16:9": (1920, 1080),
}

# Marges à laisser libres (haut, droite, bas, gauche), en pixels. En 9:16, on retient le plus
# strict de TikTok In-Feed (240/120/660/120) et des Reels Meta (14 %/6 %/35 %).
MARGES = {
    "9:16": (270, 120, 672, 120),
    "4:5": (65, 65, 65, 65),
    "1:1": (65, 65, 65, 65),
    "16:9": (54, 96, 54, 96),
}
# Colonne des boutons (profil, j'aime, partage) : rien d'important à droite de x, sous y.
ICONES = {"9:16": (900, 840)}

EXT_IMAGES = {".png", ".jpg", ".jpeg", ".webp", ".avif", ".bmp"}
EXT_VIDEOS = {".mp4", ".mov", ".webm", ".mkv", ".m4v", ".avi", ".gif"}

CADRAGES = ("remplir", "flou", "carte", "entier")
MOUVEMENTS = (
    "fixe", "zoom-avant", "zoom-arriere",
    "pan-gauche", "pan-droite", "pan-haut", "pan-bas",
)
TRANSITIONS = (
    "coupe", "fondu", "glisse-gauche", "glisse-droite", "glisse-haut", "glisse-bas",
    "zoom", "flash",
)
ANIMATIONS = (
    "aucune", "pop", "fondu", "glisse-haut", "glisse-bas", "glisse-gauche",
    "glisse-droite", "machine",
)
POSITIONS = ("haut", "centre", "bas")


class ErreurStudio(Exception):
    """Erreur dont le message dit à l'équipe quoi corriger."""


# --------------------------------------------------------------------------- charte

CHARTE_NEUTRE = {
    "nom": "Neutre",
    "couleurs": {
        "principale": "#ff9f1a",
        "secondaire": "#00bfa6",
        "texte": "#1f2937",
        "clair": "#ffffff",
        "sombre": "#111827",
        "fond": ["#ffffff", "#f3f4f6"],
    },
    "polices": {"titre": "Inter Black", "texte": "Inter Bold"},
    "logo": None,
    "styles": {},
}

# Tailles en pixels pour une image dont le petit côté fait 1080 px.
STYLES = {
    "accroche": {
        "police": "titre", "taille": 96, "couleur": "clair", "accent": "principale",
        "contour": 13, "couleur_contour": "sombre", "ombre": 0.35, "interligne": 1.12,
    },
    "titre": {
        "police": "titre", "taille": 88, "couleur": "texte", "accent": "principale",
        "interligne": 1.1,
    },
    "titre-clair": {
        "police": "titre", "taille": 88, "couleur": "clair", "accent": "principale",
        "ombre": 0.55, "interligne": 1.1,
    },
    "texte": {
        "police": "texte", "taille": 52, "couleur": "texte", "accent": "principale",
        "interligne": 1.3,
    },
    "etiquette": {
        "police": "texte", "taille": 50, "couleur": "texte", "accent": "texte",
        "fond": "principale", "ombre": 0.18, "interligne": 1.3,
    },
    "bulle": {
        "police": "texte", "taille": 54, "couleur": "texte", "accent": "principale",
        "fond": "clair", "fond_par_ligne": True, "ombre": 0.18, "interligne": 1.42,
    },
    "cta": {
        "police": "titre", "taille": 64, "couleur": "texte", "accent": "clair",
        "fond": "principale", "marge": [0.75, 0.5], "rayon": 0.5, "ombre": 0.28,
        "interligne": 1.2,
    },
    "prix": {
        "police": "titre", "taille": 150, "couleur": "principale", "accent": "clair",
        "contour": 14, "couleur_contour": "sombre", "ombre": 0.35, "interligne": 1.05,
    },
    "mention": {
        "police": "texte", "taille": 32, "couleur": "texte", "accent": "texte",
        "interligne": 1.3,
    },
    "sous-titres": {
        "police": "titre", "taille": 74, "couleur": "clair", "accent": "principale",
        "contour": 12, "couleur_contour": "sombre", "ombre": 0.3, "interligne": 1.18,
    },
    "vote-question": {
        "police": "titre", "taille": 84, "couleur": "clair", "accent": "principale",
        "contour": 12, "couleur_contour": "sombre", "ombre": 0.35, "interligne": 1.12,
    },
    "vote-choix": {
        "police": "titre", "taille": 56, "couleur": "texte", "accent": "principale",
        "fond": "clair", "interligne": 1.16, "alignement": "gauche",
    },
    "vote-consigne": {
        "police": "texte", "taille": 44, "couleur": "clair", "accent": "principale",
        "contour": 8, "couleur_contour": "sombre", "interligne": 1.25,
    },
}

NOMBRE = (int, float)

# Une clé absente d'ici est refusée : une faute de frappe ne passe jamais en silence.
SCHEMAS = {
    "montage": {
        "titre": str, "format": tuple(FORMATS), "ips": NOMBRE, "charte": str,
        "scenes": list, "textes": list, "images": list, "sous_titres": (dict, bool),
        "audio": dict, "vote": (dict, list), "variantes": dict, "note": str,
    },
    "vote": {
        "id": str, "scene": str, "decalage": NOMBRE, "duree": NOMBRE, "question": str, "a": str, "b": str,
        "image_a": str, "image_b": str, "haut": NOMBRE, "consigne": str, "apparitions": list, "barre": bool, "choisi": ("a", "b"), "note": str,
    },
    "reglages": {"duree": list, "vote": bool, "note": str},
    "scene": {
        "id": str, "source": str, "paroles": str, "voix": str, "avant": NOMBRE, "apres": NOMBRE,
        "duree": NOMBRE, "debut": NOMBRE,
        "vitesse": NOMBRE, "cadrage": CADRAGES, "centre": list, "largeur": NOMBRE, "position": POSITIONS,
        "fond": (str, list), "assombrir": NOMBRE, "noir": bool,
        "zoom": NOMBRE, "mouvement": MOUVEMENTS, "intensite": NOMBRE,
        "luminosite": NOMBRE, "contraste": NOMBRE, "saturation": NOMBRE,
        "transition": TRANSITIONS, "duree_transition": NOMBRE,
        "garder_son": ("voix", "ambiance"), "volume": NOMBRE, "note": str,
    },
    "texte": {
        "id": str, "texte": str, "style": str, "scene": str, "debut": NOMBRE, "fin": NOMBRE,
        "decalage": NOMBRE, "duree": NOMBRE,
        "position": POSITIONS, "sous": str, "x": NOMBRE, "y": NOMBRE, "largeur": NOMBRE,
        "alignement": ("gauche", "centre", "droite"), "rotation": NOMBRE,
        "taille": NOMBRE, "couleur": str, "accent": str, "fond": (str, bool),
        "animation": ANIMATIONS, "sortie": ("aucune", "fondu"), "note": str,
    },
    "image": {
        "id": str, "fichier": str, "logo": bool, "scene": str, "debut": NOMBRE, "fin": NOMBRE,
        "decalage": NOMBRE, "duree": NOMBRE,
        "position": POSITIONS, "sous": str, "x": NOMBRE, "y": NOMBRE, "largeur": NOMBRE,
        "rotation": NOMBRE, "opacite": NOMBRE, "rayon": NOMBRE, "ombre": bool,
        "animation": tuple(a for a in ANIMATIONS if a != "machine"),
        "sortie": ("aucune", "fondu"), "note": str,
    },
    "sous_titres": {
        "mots": str, "position": POSITIONS, "y": NOMBRE, "taille": NOMBRE,
        "mots_par_ecran": int, "surlignage": ("couleur", "boite", "aucun"),
        "couleur": str, "accent": str, "majuscules": bool, "masquer": list, "note": str,
    },
    "audio": {
        "voix": (dict, list), "musique": dict, "bruitages": list, "note": str,
    },
    "voix": {"fichier": str, "debut": NOMBRE, "volume": NOMBRE, "note": str},
    "musique": {
        "fichier": str, "ambiance": str, "envolee": NOMBRE, "niveau": NOMBRE,
        "attenuation": NOMBRE, "depart": NOMBRE, "silences": list, "note": str,
    },
    "bruitage": {
        "son": str, "fichier": str, "a": NOMBRE, "scene": str, "decalage": NOMBRE,
        "duree": NOMBRE, "volume": NOMBRE, "note": str,
    },
}


def verifier_cles(objet: dict, schema: str, ou: str) -> None:
    """Refuse les clés inconnues et les valeurs du mauvais type, avec une suggestion."""
    attendu = SCHEMAS[schema]
    if not isinstance(objet, dict):
        raise ErreurStudio(f"{ou} : un objet {{…}} est attendu, pas {type(objet).__name__}.")
    for cle, valeur in objet.items():
        if cle not in attendu:
            proches = difflib.get_close_matches(cle, attendu, n=1)
            piste = f" Vouliez-vous dire « {proches[0]} » ?" if proches else ""
            raise ErreurStudio(
                f"{ou} : clé inconnue « {cle} ».{piste} Clés possibles : {', '.join(attendu)}."
            )
        regle = attendu[cle]
        if isinstance(regle, tuple) and regle and isinstance(regle[0], str):
            if valeur not in regle:
                proches = difflib.get_close_matches(str(valeur), regle, n=1)
                piste = f" Vouliez-vous dire « {proches[0]} » ?" if proches else ""
                raise ErreurStudio(
                    f"{ou} : « {cle} » vaut « {valeur} », or il faut l'une de ces valeurs : "
                    f"{', '.join(regle)}.{piste}"
                )
            continue
        # En Python, True est aussi un int : sans ce test, « "volume": true » passerait.
        types = regle if isinstance(regle, tuple) else (regle,)
        if not isinstance(valeur, types) or (isinstance(valeur, bool) and bool not in types):
            noms = " ou ".join(t.__name__ for t in types)
            raise ErreurStudio(
                f"{ou} : « {cle} » doit être de type {noms}, pas {type(valeur).__name__}."
            )


def lire_json(fichier: Path) -> dict:
    try:
        return json.loads(Path(fichier).read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise ErreurStudio(f"Fichier introuvable : {fichier}") from None
    except json.JSONDecodeError as e:
        raise ErreurStudio(
            f"{fichier} n'est pas un JSON valide (ligne {e.lineno}, colonne {e.colno}) : {e.msg}"
        ) from None


def fusionner(base: dict, ajout: dict, ou: str = "variante") -> dict:
    """Applique une variante. Les listes d'objets se modifient par « id » : {"id": {…}}."""
    resultat = copy.deepcopy(base)
    for cle, valeur in ajout.items():
        actuel = resultat.get(cle)
        if isinstance(actuel, list) and isinstance(valeur, dict):
            par_id = {e.get("id"): e for e in actuel if isinstance(e, dict) and e.get("id")}
            for ident, retouche in valeur.items():
                if ident not in par_id:
                    connus = ", ".join(par_id) or "aucun"
                    raise ErreurStudio(
                        f"{ou}.{cle} : aucun élément n'a l'id « {ident} » (ids connus : {connus})."
                    )
                if retouche is None:
                    actuel.remove(par_id[ident])
                else:
                    par_id[ident].update(copy.deepcopy(retouche))
        elif isinstance(actuel, dict) and isinstance(valeur, dict):
            resultat[cle] = fusionner(actuel, valeur, f"{ou}.{cle}")
        else:
            resultat[cle] = copy.deepcopy(valeur)
    return resultat


def lire_reglages(videos: Path) -> dict:
    """Ce que l'utilisateur veut pour toutes ses vidéos (videos/reglages.json, privé) : durée permise, vote à la fin."""
    fichier = Path(videos) / "reglages.json"
    if not fichier.is_file():
        return {}
    d = lire_json(fichier)
    verifier_cles(d, "reglages", fichier.name)
    duree = d.get("duree")
    if duree is not None and not (len(duree) == 2 and all(isinstance(v, NOMBRE) for v in duree) and 0 < duree[0] <= duree[1]):
        raise ErreurStudio(f"{fichier.name} : « duree » s'écrit [minimum, maximum], en secondes.")
    return d


def trouver_projet(argument: str) -> Path:
    """Accepte un nom de projet, un dossier ou un fichier .json ; renvoie le fichier."""
    for piste in (Path(argument), VIDEOS / argument):
        if piste.is_dir():
            piste = piste / "montage.json"
        if piste.is_file():
            return piste.resolve()
    existants = sorted(p.parent.name for p in VIDEOS.glob("*/montage.json"))
    raise ErreurStudio(
        f"Projet « {argument} » introuvable. Projets existants : {', '.join(existants) or 'aucun'}."
    )


def charger_charte(nom: str | None, dossier: Path) -> dict:
    charte = copy.deepcopy(CHARTE_NEUTRE)
    if not nom:
        return charte
    pistes = [dossier / nom, dossier.parent / "chartes" / f"{nom}.json", VIDEOS / "chartes" / f"{nom}.json"]
    for piste in pistes:
        if piste.is_file():
            lue = lire_json(piste)
            for cle, valeur in lue.items():
                if isinstance(charte.get(cle), dict) and isinstance(valeur, dict):
                    charte[cle].update(valeur)
                else:
                    charte[cle] = valeur
            charte["dossier"] = str(piste.parent)
            return charte
    connues = sorted(p.stem for p in (VIDEOS / "chartes").glob("*.json"))
    raise ErreurStudio(f"Charte « {nom} » introuvable. Chartes existantes : {', '.join(connues) or 'aucune'}.")


def couleur(valeur: str, charte: dict) -> tuple[int, int, int]:
    """Accepte « #rrggbb » ou un nom de couleur de la charte (« principale », « clair »…)."""
    palette = charte["couleurs"]
    code = palette.get(valeur, valeur)
    if isinstance(code, list):
        code = code[0]
    brut = str(code).lstrip("#")
    if len(brut) == 3:
        brut = "".join(c * 2 for c in brut)
    try:
        if len(brut) != 6:
            raise ValueError
        return tuple(int(brut[i:i + 2], 16) for i in (0, 2, 4))
    except ValueError:
        noms = ", ".join(palette)
        raise ErreurStudio(f"Couleur « {valeur} » inconnue : mettre #rrggbb ou un nom de la charte ({noms}).") from None


def luminance(rvb) -> float:
    def lineaire(c):
        c = c / 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, v, b = (lineaire(c) for c in rvb[:3])
    return 0.2126 * r + 0.7152 * v + 0.0722 * b


def contraste(a, b) -> float:
    """Rapport de contraste WCAG entre deux couleurs (1 = identiques, 21 = noir sur blanc)."""
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


# --------------------------------------------------------------------------- ffmpeg

def executer(commande: list, entree: bytes | None = None) -> subprocess.CompletedProcess:
    try:
        p = subprocess.run([str(c) for c in commande], input=entree, capture_output=True)
    except FileNotFoundError:
        raise ErreurStudio(f"« {commande[0]} » n'est pas installé (voir la commande « diagnostic »).") from None
    if p.returncode != 0:
        fin = p.stderr.decode("utf-8", "replace").strip().splitlines()[-8:]
        raise ErreurStudio(f"{commande[0]} a échoué :\n  " + "\n  ".join(fin))
    return p


def environnement(nom: str, module: str, paquet: str, quoi: str) -> Path:
    """Un Python isolé, créé au premier besoin : rien n'est installé dans le projet."""
    python = CACHE / nom / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
    if python.is_file() and subprocess.run([str(python), "-c", f"import {module}"], capture_output=True).returncode == 0:
        return python
    print(f"Première fois pour {quoi} : installation de l'outil (une seule fois, environ 1 minute)…", file=sys.stderr, flush=True)
    CACHE.mkdir(parents=True, exist_ok=True)
    executer([sys.executable, "-m", "venv", CACHE / nom])
    executer([python, "-m", "pip", "install", "-q", "--disable-pip-version-check", paquet])
    return python


@functools.lru_cache(maxsize=256)
def _sonder(chemin: str, _modifie: float) -> dict:
    brut = executer([
        "ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", chemin,
    ]).stdout
    d = json.loads(brut)
    flux = d.get("streams", [])
    video = next((f for f in flux if f["codec_type"] == "video"
                  and not f.get("disposition", {}).get("attached_pic")), None)
    audio = next((f for f in flux if f["codec_type"] == "audio"), None)
    infos = {
        "duree": float(d["format"].get("duration") or 0),
        "taille": int(d["format"].get("size") or 0),
        "conteneur": d["format"].get("format_name", ""),
        "video": None, "audio": None,
    }
    if video:
        rotation = 0
        for donnee in video.get("side_data_list", []):
            rotation = int(donnee.get("rotation", rotation) or 0)
        l, h = video["width"], video["height"]
        if rotation % 180:
            l, h = h, l
        num, _, den = (video.get("avg_frame_rate") or "0/1").partition("/")
        ips = float(num) / float(den or 1) if float(den or 1) else 0.0
        infos["video"] = {
            "largeur": l, "hauteur": h, "ips": ips, "codec": video.get("codec_name"),
            "pixels": video.get("pix_fmt"), "transfert": video.get("color_transfer"),
            "matrice": video.get("color_space"), "images": int(video.get("nb_frames") or 0),
            "duree": float(video.get("duration") or infos["duree"]),
        }
    if audio:
        infos["audio"] = {
            "codec": audio.get("codec_name"), "frequence": int(audio.get("sample_rate") or 0),
            "canaux": audio.get("channels"), "duree": float(audio.get("duration") or infos["duree"]),
        }
    return infos


def sonder(fichier: Path) -> dict:
    """Durée, dimensions (rotation comprise), codecs et présence de son d'un média."""
    fichier = Path(fichier)
    if not fichier.is_file():
        raise ErreurStudio(f"Fichier introuvable : {fichier}")
    return _sonder(str(fichier), fichier.stat().st_mtime)
