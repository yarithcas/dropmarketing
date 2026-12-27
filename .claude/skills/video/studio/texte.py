"""Dessin des textes : polices, emojis, retours à la ligne équilibrés, contours, étiquettes."""
from __future__ import annotations

import functools
import re
import shutil
import subprocess
from dataclasses import dataclass, field, replace
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .commun import STYLES, ErreurStudio, couleur

GRAISSES = ("Thin", "ExtraLight", "Light", "Regular", "Medium", "SemiBold", "Bold", "ExtraBold", "Black")
DOSSIERS_POLICES = [
    Path("/usr/share/fonts"), Path("/usr/local/share/fonts"), Path.home() / ".fonts",
    Path.home() / ".local/share/fonts", Path.home() / "Library/Fonts", Path("/Library/Fonts"),
    Path("/System/Library/Fonts"), Path("C:/Windows/Fonts"),
]
TAILLE_EMOJI = 109  # seule taille disponible dans la police bitmap Noto Color Emoji

# Symboles du plan de base affichés en emoji sans sélecteur de variante.
_EMOJI_BMP = "⌚⌛⏩⏪⏫⏬⏰⏳◽◾☔☕♈♉♊♋♌♍♎♏♐♑♒♓♿⚓⚡⚪⚫⚽⚾⛄⛅⛎⛔⛪⛲⛳⛵⛺⛽✅✊✋✨❌❎❓❔❕❗➕➖➗➰➿⬛⬜⭐⭕"
_BASE = f"(?:[\U0001F000-\U0001FAFF{_EMOJI_BMP}]\ufe0f?|[\u00a9\u00ae\u203c-\u3299]\ufe0f)"
_TEINTE = "[\U0001F3FB-\U0001F3FF]?"
EMOJI = re.compile(
    "([\U0001F1E6-\U0001F1FF]{2}|[0-9#*]\ufe0f\u20e3|"
    f"{_BASE}{_TEINTE}(?:\u200d(?:{_BASE}|[\u2640\u2642\u2695\u2764]\ufe0f?){_TEINTE})*)"
)

avertissements: set[str] = set()


@functools.lru_cache(maxsize=None)
def chemin_police(nom: str) -> str:
    """Trouve le fichier d'une police (« Inter Black », « Inter Bold »…), ou un repli signalé."""
    if Path(nom).is_file():
        return nom
    famille, _, graisse = nom.rpartition(" ")
    if graisse not in GRAISSES or not famille:
        famille, graisse = nom, "Regular"
    if shutil.which("fc-match"):
        sortie = subprocess.run(
            ["fc-match", "-f", "%{file}\t%{family}\t%{style}", f"{famille}:style={graisse}"],
            capture_output=True, text=True,
        ).stdout.split("\t")
        if len(sortie) == 3 and famille in sortie[1].split(",") and graisse in sortie[2]:
            return sortie[0]
    motif = f"{famille.replace(' ', '')}-{graisse}".lower()
    for dossier in DOSSIERS_POLICES:
        if dossier.is_dir():
            for f in dossier.rglob("*.[ot]tf"):
                if f.stem.lower() == motif:
                    return str(f)
    for repli in ("DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf", "Arial Bold.ttf", "arialbd.ttf"):
        for dossier in DOSSIERS_POLICES:
            if dossier.is_dir():
                trouve = next(dossier.rglob(repli), None)
                if trouve:
                    avertissements.add(f"Police « {nom} » absente : remplacée par {trouve.stem}.")
                    return str(trouve)
    raise ErreurStudio(f"Police « {nom} » introuvable, et aucune police de repli non plus.")


@functools.lru_cache(maxsize=256)
def police(nom: str, taille: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(chemin_police(nom), taille)


@functools.lru_cache(maxsize=1)
def police_emoji() -> ImageFont.FreeTypeFont | None:
    for dossier in DOSSIERS_POLICES:
        if dossier.is_dir():
            trouve = next(dossier.rglob("NotoColorEmoji.ttf"), None)
            if trouve:
                return ImageFont.truetype(str(trouve), TAILLE_EMOJI)
    avertissements.add("Aucune police d'emojis en couleur : les emojis ne seront pas affichés.")
    return None


@functools.lru_cache(maxsize=512)
def dessin_emoji(emoji: str, taille: int) -> Image.Image | None:
    p = police_emoji()
    if p is None:
        return None
    toile = Image.new("RGBA", (TAILLE_EMOJI * 2, TAILLE_EMOJI * 2), (0, 0, 0, 0))
    ImageDraw.Draw(toile).text((20, 20), emoji, font=p, embedded_color=True)
    boite = toile.getbbox()
    if boite is None:
        avertissements.add(f"L'emoji « {emoji} » n'existe pas dans la police installée.")
        return None
    image = toile.crop(boite)
    ratio = taille * 1.08 / max(image.size)
    return image.resize((max(1, round(image.width * ratio)), max(1, round(image.height * ratio))), Image.LANCZOS)


@dataclass(frozen=True)
class Style:
    police: str = "Inter Black"
    taille: float = 72
    couleur: tuple = (255, 255, 255)
    accent: tuple = (255, 159, 26)
    contour: float = 0
    couleur_contour: tuple = (17, 24, 39)
    fond: tuple | None = None
    fond_par_ligne: bool = False
    marge: tuple = (0.5, 0.36)     # horizontale et verticale, en fraction de la taille
    rayon: float = 0.3             # en fraction de la taille
    ombre: float = 0.0             # opacité de l'ombre portée
    interligne: float = 1.15
    alignement: str = "centre"
    majuscules: bool = False

    @classmethod
    def depuis(cls, nom: str, charte: dict, unite: float, **retouches) -> "Style":
        """Style nommé, adapté à la charte puis aux retouches du montage."""
        propres = charte.get("styles", {})
        if nom not in STYLES and nom not in propres:
            raise ErreurStudio(f"Style « {nom} » inconnu. Styles : {', '.join({**STYLES, **propres})}.")
        d = {**STYLES.get(nom, {}), **propres.get(nom, {}), **{k: v for k, v in retouches.items() if v is not None}}
        for cle in ("couleur", "accent", "couleur_contour", "fond"):
            if isinstance(d.get(cle), str):
                d[cle] = couleur(d[cle], charte)
        if d.get("fond") is False:
            d["fond"] = None
        d["police"] = charte["polices"].get(d["police"], d["police"])
        d["taille"] = d["taille"] * unite
        d["contour"] = d.get("contour", 0) * unite
        if "marge" in d:
            d["marge"] = tuple(d["marge"])
        return cls(**d)


@dataclass
class Morceau:
    texte: str
    accent: bool
    emoji: bool
    largeur: float = 0.0


@dataclass
class Mot:
    morceaux: list[Morceau]
    index: int
    largeur: float = 0.0


@dataclass
class Sprite:
    """Image prête à poser. (dx, dy) place la boîte logique l×h à l'intérieur de l'image."""
    image: Image.Image
    dx: int
    dy: int
    l: int
    h: int
    lignes: int = 1
    reduction: float = 1.0
    mots: int = 0
    caracteres: int = 0


def lier_ponctuation(texte: str) -> str:
    """Colle « ? ! : ; % € » au mot précédent : jamais seuls en début de ligne."""
    texte = re.sub(r" +([?!:;»%€]+)", "\u00a0\\1", texte)
    return re.sub(r"(«) +", "\\1\u00a0", texte)


def decouper(texte: str) -> list[list[Mot]]:
    """Découpe en lignes voulues puis en mots ; *mot* passe dans la couleur d'accent."""
    lignes, accent, index = [], False, 0
    for ligne in lier_ponctuation(texte.strip()).split("\n"):
        mots = []
        for brut in ligne.split(" "):
            if not brut:
                continue
            morceaux = []
            for i, partie in enumerate(re.split(r"(?<!\\)\*", brut)):
                if i:
                    accent = not accent
                for j, bout in enumerate(EMOJI.split(partie.replace("\\*", "*"))):
                    if bout:
                        morceaux.append(Morceau(bout, accent, bool(j % 2)))
            if morceaux:
                mots.append(Mot(morceaux, index))
                index += 1
        lignes.append(mots)
    return lignes


def texte_nu(texte: str) -> str:
    return re.sub(r"(?<!\\)\*", "", texte).replace("\\*", "*")


def _mesurer(mots: list[Mot], style: Style, taille: int) -> None:
    p = police(style.police, taille)
    for mot in mots:
        for m in mot.morceaux:
            if m.emoji:
                image = dessin_emoji(m.texte, taille)
                m.largeur = image.width + taille * 0.08 if image else 0.0
            else:
                m.largeur = p.getlength(m.texte)
        mot.largeur = sum(m.largeur for m in mot.morceaux)


def _repartir(mots: list[Mot], maximum: float, espace: float) -> list[list[Mot]]:
    """Le moins de lignes possible, puis les lignes les plus équilibrées possible."""
    n = len(mots)
    if n == 0:
        return [[]]

    def largeur(i, j):
        return sum(m.largeur for m in mots[i:j]) + espace * (j - i - 1)

    # meilleur[i] = (nombre de lignes, déséquilibre, fin de la première ligne) pour mots[i:]
    meilleur: list = [None] * n + [(0, 0.0, n)]
    for i in range(n - 1, -1, -1):
        for j in range(i + 1, n + 1):
            l = largeur(i, j)
            if l > maximum and j > i + 1:
                break
            suite = meilleur[j]
            candidat = (suite[0] + 1, suite[1] + (maximum - l) ** 2, j)
            if meilleur[i] is None or candidat[:2] < meilleur[i][:2]:
                meilleur[i] = candidat
    lignes, i = [], 0
    while i < n:
        j = meilleur[i][2]
        lignes.append(mots[i:j])
        i = j
    return lignes


def dessiner(
    texte: str, style: Style, largeur_max: float, hauteur_max: float | None = None,
    actif: int | None = None, surlignage: str = "couleur", visibles: int | None = None,
) -> Sprite:
    """Rend un bloc de texte.

    actif/surlignage : mot mis en avant (sous-titres animés).
    visibles : nombre de caractères déjà « tapés » (animation machine), sans changer la mise en page.
    """
    if style.majuscules:
        texte = texte.upper()
    voulues = decouper(texte)
    tous = [m for ligne in voulues for m in ligne]
    if not tous:
        raise ErreurStudio("Un texte est vide.")

    marge_h = style.marge[0] * style.taille if style.fond else 0
    disponible = largeur_max - 2 * marge_h - 2 * style.contour
    taille = max(8, round(style.taille))
    while True:
        _mesurer(tous, style, taille)
        p = police(style.police, taille)
        espace = p.getlength(" ")
        lignes = [l for voulue in voulues for l in _repartir(voulue, disponible, espace)]
        pas = taille * style.interligne
        haut_capitale = -p.getbbox("H", anchor="ls")[1]
        bas_lettre = p.getbbox("p", anchor="ls")[3]
        marge_v = style.marge[1] * taille if style.fond else 0
        hauteur = haut_capitale + pas * (len(lignes) - 1) + (2 * marge_v if style.fond else bas_lettre)
        trop_large = max(m.largeur for m in tous) > disponible
        trop_haut = hauteur_max is not None and hauteur > hauteur_max
        if not (trop_large or trop_haut) or taille <= style.taille * 0.5:
            break
        taille = int(taille * 0.95)
    reduction = taille / max(1.0, style.taille)
    marge_h = style.marge[0] * taille if style.fond else 0
    contour = round(style.contour * reduction)

    largeurs = [sum(m.largeur for m in l) + espace * max(0, len(l) - 1) for l in lignes]
    l_bloc = max(largeurs) + 2 * marge_h + 2 * contour
    h_bloc = hauteur + 2 * contour
    flou = taille * 0.12
    debord = int(3 * flou + taille * 0.35) + contour
    toile = (int(l_bloc + 2 * debord) + 1, int(h_bloc + 2 * debord) + 1)

    calque_fond = Image.new("RGBA", toile, (0, 0, 0, 0))
    calque_texte = Image.new("RGBA", toile, (0, 0, 0, 0))
    dfond, dtexte = ImageDraw.Draw(calque_fond), ImageDraw.Draw(calque_texte)
    base0 = debord + contour + marge_v + haut_capitale
    rayon = style.rayon * taille

    def rectangle(x0, y0, x1, y1, r, teinte):
        r = max(0, min(r, (x1 - x0) / 2, (y1 - y0) / 2))
        dfond.rounded_rectangle((x0, y0, x1, y1), radius=r, fill=(*teinte, 255))

    if style.fond and not style.fond_par_ligne:
        # Un bloc d'une seule ligne accepte un rayon « pilule » ; au-delà, coins modérés.
        rectangle(debord, debord, debord + l_bloc, debord + h_bloc, rayon if len(lignes) > 1 else rayon * 2, style.fond)

    poses = []  # (x, ligne de base, morceau, couleur)
    vus = 0
    for i, (ligne, largeur) in enumerate(zip(lignes, largeurs)):
        base = base0 + i * pas
        libre = l_bloc - 2 * (marge_h + contour) - largeur
        x = debord + contour + marge_h + {"gauche": 0, "centre": libre / 2, "droite": libre}[style.alignement]
        if style.fond and style.fond_par_ligne and ligne:
            rectangle(x - marge_h, base - haut_capitale - marge_v, x + largeur + marge_h, base + marge_v, rayon, style.fond)
        for mot in ligne:
            en_avant = actif is not None and mot.index == actif
            if en_avant and surlignage == "boite":
                m = taille * 0.16
                rectangle(x - m, base - haut_capitale - m * 1.2, x + mot.largeur + m, base + m * 1.5, taille * 0.18, style.accent)
            for morceau in mot.morceaux:
                teinte = style.couleur
                if morceau.accent or (en_avant and surlignage == "couleur"):
                    teinte = style.accent
                elif en_avant and surlignage == "boite":
                    teinte = style.couleur_contour
                bout = morceau.texte
                if visibles is not None:
                    reste = visibles - vus
                    vus += len(morceau.texte)
                    bout = bout if (morceau.emoji and reste > 0) else bout[:max(0, reste)]
                if bout:
                    sans_contour = en_avant and surlignage == "boite"
                    poses.append((x, base, replace(morceau, texte=bout), teinte, sans_contour))
                x += morceau.largeur
            x += espace

    # Tous les contours d'abord : celui d'un mot ne doit pas mordre sur la lettre voisine.
    if contour:
        for x, base, m, _, sans in poses:
            if not m.emoji and not sans:
                dtexte.text((x, base), m.texte, font=p, anchor="ls", fill=(*style.couleur_contour, 255),
                            stroke_width=contour, stroke_fill=(*style.couleur_contour, 255))
    for x, base, m, teinte, _ in poses:
        if m.emoji:
            image = dessin_emoji(m.texte, taille)
            if image:
                y = base - haut_capitale / 2 - image.height / 2
                calque_texte.alpha_composite(image, (round(x + taille * 0.04), max(0, round(y))))
        else:
            dtexte.text((x, base), m.texte, font=p, anchor="ls", fill=(*teinte, 255))

    plein = Image.alpha_composite(calque_fond, calque_texte)
    if style.ombre:
        alpha = plein.getchannel("A").filter(ImageFilter.GaussianBlur(flou))
        ombre = Image.new("RGBA", toile, (0, 0, 0, 0))
        decale = Image.new("L", toile, 0)
        decale.paste(alpha, (0, round(taille * 0.07)))
        ombre.putalpha(decale.point(lambda a: int(a * style.ombre)))
        plein = Image.alpha_composite(ombre, plein)

    nu = "".join(m.texte for mot in tous for m in mot.morceaux)
    return Sprite(plein, debord, debord, round(l_bloc), round(h_bloc), len(lignes), reduction, len(tous), len(nu))


def dessiner_logo(charte: dict, largeur: float) -> Sprite:
    """Logo de la charte : un fichier image, ou des pastilles suivies du nom de la marque."""
    logo = charte.get("logo")
    if not logo:
        raise ErreurStudio(f"La charte « {charte['nom']} » n'a pas de logo.")
    if logo.get("fichier"):
        chemin = Path(charte.get("dossier", ".")) / logo["fichier"]
        if not chemin.is_file():
            raise ErreurStudio(f"Logo introuvable : {chemin}")
        image = Image.open(chemin).convert("RGBA")
        image = image.resize((round(largeur), round(image.height * largeur / image.width)), Image.LANCZOS)
        return Sprite(image, 0, 0, image.width, image.height)

    nom, teintes = logo.get("texte", charte["nom"]), logo.get("points", [])
    p_nom = charte["polices"].get("logo", charte["polices"]["texte"])
    # Dessin à taille fixe, puis mise à la largeur demandée.
    taille = 200
    p = police(p_nom, taille)
    diametre, ecart = taille * 16 / 24, taille * 4 / 24
    l_points = len(teintes) * (diametre + ecart) + (ecart if teintes else 0)
    haut = -p.getbbox("H", anchor="ls")[1]
    bas = p.getbbox("p", anchor="ls")[3]
    l, h = int(l_points + p.getlength(nom)) + 4, int(haut + bas) + 4
    s = 2  # suréchantillonnage pour des pastilles bien rondes
    toile = Image.new("RGBA", (l * s, h * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(toile)
    for i, teinte in enumerate(teintes):
        x = i * (diametre + ecart)
        y = haut / 2 - diametre / 2
        d.ellipse((x * s, y * s, (x + diametre) * s, (y + diametre) * s), fill=(*couleur(teinte, charte), 255))
    d.text((l_points * s, haut * s), nom, font=police(p_nom, taille * s), anchor="ls",
           fill=(*couleur(logo.get("couleur", "texte"), charte), 255))
    image = toile.resize((round(largeur), round(h * largeur / l)), Image.LANCZOS)
    return Sprite(image, 0, 0, image.width, image.height)
