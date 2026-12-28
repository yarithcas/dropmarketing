"""Écran de vote : une question, deux cartes A et B, et le temps qui file. Le même à chaque épisode."""
from __future__ import annotations

from PIL import Image, ImageDraw, ImageFilter, ImageOps

from .commun import MARGES, ErreurStudio, contraste, couleur, verifier_cles
from .texte import Sprite, Style, dessiner, police

APPARITIONS = (0.0, 0.5, 0.9)  # question, A, B, en secondes après le début
ESPACE = 32


def blocs(d) -> list[dict]:
    """« vote » accepte un objet, ou une liste : le rappel du dernier vote au début, le nouveau à la fin."""
    liste = d if isinstance(d, list) else [d] if d else []
    for i, v in enumerate(liste):
        ou = (v.get("id") if isinstance(v, dict) else None) or (f"vote {i + 1}" if i else "vote")
        verifier_cles(v, "vote", ou)
        for cle in ("scene", "a", "b"):
            if not str(v.get(cle, "")).strip():
                raise ErreurStudio(f"{ou} : « {cle} » manque. Il faut une scène et deux choix, a et b.")
        if bool(v.get("image_a")) != bool(v.get("image_b")):
            raise ErreurStudio(f"{ou} : donner une image aux deux choix, ou à aucun. Une carte plus belle que l'autre fausse le vote.")
        temps = v.get("apparitions", APPARITIONS)
        if len(temps) != 3 or any(isinstance(t, bool) or not isinstance(t, (int, float)) or t < 0 for t in temps):
            raise ErreurStudio(f"{ou} : « apparitions » contient trois nombres de secondes : question, A, B.")
    return [{**v, "id": v.get("id") or (f"vote {i + 1}" if i else "vote")} for i, v in enumerate(liste)]


def _carte(lettre: str, texte: Sprite, l: float, h: float, u: float, style: Style, charte: dict, choisie: bool, photo: Image.Image | None = None) -> Sprite:
    """Une carte : la lettre dans un rond, puis le choix. Avec une image, elle est en haut et le texte dessous.
    Dessinée en double taille pour des bords nets."""
    m, s = round(34 * u), 2
    fond = style.accent if choisie else style.fond
    toile = Image.new("RGBA", (round(l + 2 * m) * s, round(h + 2 * m) * s), (0, 0, 0, 0))
    ombre = Image.new("L", toile.size, 0)
    cadre = [v * s for v in (m, m, m + l, m + h)]
    ImageDraw.Draw(ombre).rounded_rectangle([cadre[0], cadre[1] + 8 * u * s, cadre[2], cadre[3] + 8 * u * s], 30 * u * s, fill=110)
    toile.putalpha(ombre.filter(ImageFilter.GaussianBlur(9 * u * s)))
    d = ImageDraw.Draw(toile)
    d.rounded_rectangle(cadre, 30 * u * s, fill=(*fond, 255))
    r = 48 * u if photo is None else 40 * u
    cx, cy = m + 28 * u + r, m + h / 2
    if photo is not None:
        bord, cote = 12 * u, l - 24 * u
        vue = ImageOps.fit(photo, (round(cote) * s, round(cote) * s), Image.LANCZOS)
        coins = Image.new("L", vue.size, 0)
        ImageDraw.Draw(coins).rounded_rectangle((0, 0, vue.width - 1, vue.height - 1), 20 * u * s, fill=255)
        toile.paste(vue, (round((m + bord) * s), round((m + bord) * s)), coins)
        cx = cy = m + bord + 14 * u + r
    rond, encre = (style.fond, style.accent) if choisie else (style.accent, None)
    if encre is None or contraste(rond, encre) < 3:
        encre = max((couleur(c, charte) for c in ("clair", "sombre")), key=lambda c: contraste(rond, c))
    d.ellipse([v * s for v in (cx - r, cy - r, cx + r, cy + r)], fill=(*rond, 255))
    p = police(style.police, round(60 * u * s))
    boite = p.getbbox(lettre, anchor="ls")
    d.text((cx * s - (boite[0] + boite[2]) / 2, cy * s - (boite[1] + boite[3]) / 2), lettre, font=p, anchor="ls", fill=(*encre, 255))
    toile = toile.resize((toile.width // s, toile.height // s), Image.LANCZOS)
    x, y = m + 28 * u + 2 * r + 26 * u, cy - texte.h / 2
    if photo is not None:
        x, y = m + (l - texte.l) / 2, m + l - 12 * u + (h - l + 12 * u - texte.h) / 2
    toile.alpha_composite(texte.image, (max(0, round(x - texte.dx)), max(0, round(y - texte.dy))))
    return Sprite(toile, m, m, round(l), round(h), texte.lignes, texte.reduction)


def _jauge(l: float, h: float, teinte: tuple, alpha: int = 255) -> Image.Image:
    s = 2
    image = Image.new("RGBA", (max(1, round(l)) * s, max(1, round(h)) * s), (0, 0, 0, 0))
    ImageDraw.Draw(image).rounded_rectangle((0, 0, image.width - 1, image.height - 1), min(image.size) / 2, fill=(*teinte, alpha))
    return image.resize((image.width // s, image.height // s), Image.LANCZOS)


def remplissage(l: float, h: float, part: float, teinte: tuple) -> Sprite:
    """Ce qu'il reste de temps, calé à gauche dans la place de la jauge entière."""
    image = Image.new("RGBA", (max(1, round(l)), max(1, round(h))), (0, 0, 0, 0))
    if l * part >= h:
        image.alpha_composite(_jauge(l * part, h, teinte))
    return Sprite(image, 0, 0, image.width, image.height)


def poser(m, d: dict, creer) -> list:
    """Les éléments d'un vote, empilés au milieu de la zone visible. creer(id, genre, retouches, début, fin, x, y, image, style)."""
    ident = d["id"]
    debut, fin = m.instants({k: v for k, v in d.items() if k in ("scene", "decalage", "duree")}, ident)
    haut, _, bas, _ = (v * m.k for v in MARGES[m.format])
    if "haut" in d:  # un visage occupe le haut de l'image : le vote commence plus bas
        if not 0 <= d["haut"] <= 0.5:
            raise ErreurStudio(f"{ident} : « haut » va de 0 à 0.5 (0.26 = commencer au quart de l'écran).")
        haut = max(haut, d["haut"] * m.h)
    place, l = m.h - bas - haut, m.largeur_utile(m.h - bas)
    choisi, question = d.get("choisi"), d.get("question", "").strip()
    consigne = d.get("consigne", "" if choisi else "Écris *A* ou *B* en commentaire").strip()
    barre = d.get("barre", not choisi)
    photos = {x: Image.open(m.chemin(d[f"image_{x}"], ident)).convert("RGB") for x in "ab" if d.get(f"image_{x}")}
    if photos:
        l = min((l - ESPACE * m.u) / 2, place * 0.42)  # deux cartes côte à côte, sans dépasser en hauteur
    for facteur in (1.0, 0.92, 0.85, 0.78, 0.7):
        u = m.u * facteur
        style_q, style_c = Style.depuis("vote-question", m.charte, u), Style.depuis("vote-choix", m.charte, u)
        style_n = Style.depuis("vote-consigne", m.charte, u)
        forme = {"fond": False, **({"taille": 42, "alignement": "centre"} if photos else {})}
        nu = Style.depuis("vote-choix", m.charte, u, **forme)
        textes = {}
        for x in "ab":
            style = nu
            if x == choisi:  # la carte gagnante est remplie de la couleur d'accent
                encre = max(("clair", "sombre", "texte"), key=lambda c: contraste(style_c.accent, couleur(c, m.charte)))
                style = Style.depuis("vote-choix", m.charte, u, couleur=encre, accent=encre, **forme)
            textes[x] = dessiner(d[x], style, l - (36 if photos else 28 + 96 + 26 + 30) * u)
        h = max(172 * u, *(t.h + 56 * u for t in textes.values())) if not photos else l - 12 * u + max(t.h for t in textes.values()) + 44 * u
        pile = [("question", dessiner(question, style_q, m.largeur_utile(haut + 200 * u)))] if question else []
        pile += [(x, _carte(x.upper(), textes[x], l, h, u, style_c, m.charte, x == choisi, photos.get(x))) for x in "ab"]
        large = 2 * l + ESPACE * m.u if photos else l
        if consigne:
            pile.append(("consigne", dessiner(consigne, style_n, large)))
        if barre:
            piste = _jauge(large, 16 * u, couleur("clair", m.charte), 90)
            pile.append(("temps", Sprite(piste, 0, 0, piste.width, piste.height)))
        rangees = [s.h for nom, s in pile if not (photos and nom == "b")]
        total = sum(rangees) + ESPACE * u * (len(rangees) - 1)
        if total <= place and min(s.reduction for _, s in pile) >= 0.85:
            break
    else:
        raise ErreurStudio(f"{ident} : trop de texte pour l'écran. Viser 40 signes pour la question, 30 pour chaque choix.")
    t = dict(zip(("question", "a", "b"), d.get("apparitions", APPARITIONS if question else (0, 0, 0.4))))
    t["consigne"] = t["temps"] = max(t.values()) + 0.3
    y, faits = haut + (place - total) / 2, []
    for nom, sprite in pile:
        a = debut + round(t[nom] * m.ips)
        if a >= fin - m.ips / 2:
            raise ErreurStudio(f"{ident} : la scène « {d['scene']} » est trop courte pour montrer les deux choix. L'allonger (« duree »).")
        retouches = {"animation": "glisse-haut" if nom in "ab" else "pop" if nom == "question" else "fondu"}
        if choisi and nom in "ab" and nom != choisi:
            sprite.image.putalpha(sprite.image.getchannel("A").point(lambda v: int(v * 0.4)))
        style = {"question": style_q, "consigne": style_n}.get(nom, style_c)
        x = m.l / 2 + (l + ESPACE * m.u) / 2 * {"a": -1, "b": 1}.get(nom, 0) if photos else m.l / 2
        faits.append(creer(f"{ident} : {nom.upper() if nom in 'ab' else nom}", nom, retouches, a, fin, x, y + sprite.h / 2, sprite, style))
        if not (photos and nom == "a"):
            y += sprite.h + ESPACE * u
    return faits
