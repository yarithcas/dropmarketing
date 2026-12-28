"""Contrôle qualité : le montage avant le rendu, puis le fichier final. Chaque constat dit quoi corriger."""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from .audio import CIBLE_LUFS
from .commun import FORMATS, ICONES, MARGES, ErreurStudio, contraste, executer, sonder
from .texte import police, texte_nu


@dataclass
class Constat:
    grave: bool
    message: str


def _heure(t: float) -> str:
    return f"{t:.1f} s"


def _recouvre(a, b, jeu: float) -> bool:
    return a[0] < b[2] - jeu and b[0] < a[2] - jeu and a[1] < b[3] - jeu and b[1] < a[3] - jeu


def verifier_montage(m) -> list[Constat]:
    """Tout ce qui se voit avant de rendre : zones cachées, lisibilité, rythme, qualité des sources."""
    c = [Constat(False, a) for a in dict.fromkeys(m.avertissements)]
    k, ips = m.k, m.ips
    haut, droite, bas, gauche = (v * k for v in MARGES[m.format])
    icones = tuple(v * k for v in ICONES[m.format]) if m.format in ICONES else None
    boites_st = {}
    for a, b, g in m.groupes:
        s = m.sprite_st(g, None)
        y = m.y_sous_titre(s)
        boites_st[(a, b)] = (m.l / 2 - s.l / 2, y - s.h / 2, m.l / 2 + s.l / 2, y + s.h / 2)

    elements = [(e.id, e.debut, e.fin, e.boite, e.genre) for e in m.calques]
    elements += [("sous-titres", a, b, boite, "sous-titres") for (a, b), boite in boites_st.items()]
    deja = set()
    for ident, a, b, (x0, y0, x1, y1), genre in elements:
        jeu = 4 * k
        ou = []
        if y0 < haut - jeu:
            ou.append("en haut (heure, onglets)")
        if y1 > m.h - bas + jeu:
            ou.append("en bas (légende, bouton)")
        if x0 < gauche * 0.5 - jeu or x1 > m.l - droite * 0.5 + jeu:
            ou.append("sur les bords")
        if icones and x1 > icones[0] + jeu and y1 > icones[1] + jeu:
            ou.append("sous les boutons de droite (j'aime, partage)")
        if ou and (ident, tuple(ou)) not in deja:
            deja.add((ident, tuple(ou)))
            c.append(Constat(True, f"« {ident} » à {_heure(a / ips)} sort de la zone visible : {', '.join(ou)}. Déplacer (« position », « y ») ou réduire (« taille », « largeur »)."))
    for i, (ia, a0, a1, ba, _) in enumerate(elements):
        for ib, b0, b1, bb, _ in elements[i + 1:]:
            paire = tuple(sorted((ia, ib)))
            if ia != ib and max(a0, b0) < min(a1, b1) and paire not in deja and _recouvre(ba, bb, 6 * k):
                deja.add(paire)
                c.append(Constat(True, f"« {ia} » et « {ib} » se chevauchent à {_heure(max(a0, b0) / ips)}. Utiliser « sous », changer « position » ou décaler dans le temps."))

    for e in m.calques:
        if e.genre != "texte":
            continue
        texte, duree = texte_nu(e.d["texte"]), (e.fin - e.debut) / ips
        besoin = max(0.7, len(texte) / 17)
        if duree < besoin:
            c.append(Constat(True, f"« {e.id} » reste {_heure(duree)} : il en faut {_heure(besoin)} pour lire {len(texte)} signes. Allonger ou raccourcir la phrase."))
        if e.sprite.lignes > 4:
            c.append(Constat(False, f"« {e.id} » occupe {e.sprite.lignes} lignes : viser trois lignes au plus."))
        if not e.style.contour:
            c += _contraste(m, e)

    # Accroche : quelque chose à lire ou à entendre dans la première demi-seconde.
    premiere = [e for e in m.calques if e.debut <= 0.5 * ips and e.genre in ("texte", "vote")]
    voix = [g for g in m.mots if g.debut <= 0.8]
    if not premiere and not voix:
        c.append(Constat(True, "Rien à lire ni à entendre dans la première seconde : poser l'accroche dès l'image 0."))
    if m.reglages.get("duree"):
        mini, maxi = m.reglages["duree"]
        if not mini <= m.duree <= maxi:
            c.append(Constat(True, f"La vidéo dure {_heure(m.duree)} : il faut de {mini:g} à {maxi:g} s (videos/reglages.json)."))
    elif m.duree > 60:
        c.append(Constat(False, f"La vidéo dure {m.duree:.0f} s : la règle de Plume est de 30 à 60 s."))
    c += _votes(m)
    fixe = 0.0
    for i, s in enumerate(m.scenes):
        duree = s.images / ips
        if duree > 4.5:
            change = sum(1 for e in m.calques if s.debut < e.debut < s.debut + s.images)
            if duree / (change + 1) > 4.5:
                c.append(Constat(False, f"{s.id} dure {_heure(duree)} sans changement visuel : le spectateur risque de partir. Couper en deux cadrages ou ajouter un élément."))
        bouge = any(a < s.debut + s.images and s.debut < b for a, b, _ in m.votes)  # la barre du vote se vide
        fixe = fixe + duree if s.genre != "video" and s.d.get("mouvement", "fixe") == "fixe" and not bouge else 0.0
        if fixe > 3:
            c.append(Constat(False, f"{s.id} : image fixe pendant plus de 3 s. Ajouter un « mouvement »."))
            fixe = 0.0
        if s.genre != "fond" and s.echelle > 2:
            c.append(Constat(True, f"{s.id} : l'image source est agrandie {s.echelle:.1f} fois, elle sera floue. Utiliser une image plus grande, ou « cadrage » : \"carte\" ou \"flou\"."))
        elif s.genre != "fond" and s.echelle > 1.6:
            c.append(Constat(False, f"{s.id} : l'image source est agrandie {s.echelle:.1f} fois : regarder la netteté sur la planche."))
        if s.genre == "video" and s.d.get("vitesse", 1) < 1:
            ips_source = sonder(s.source)["video"]["ips"] * s.d["vitesse"]
            if ips_source and ips_source < 15:
                c.append(Constat(False, f"{s.id} : ralenti à {ips_source:.0f} images par seconde réelles, le mouvement sera saccadé."))
    if m.mots:
        for _, _, g in m.groupes:
            duree = g[-1].fin - g[0].debut
            signes = sum(len(x.mot) + 1 for x in g)
            if duree > 0.2 and signes / duree > 32:
                c.append(Constat(False, f"Sous-titre « {' '.join(x.mot for x in g)} » à {_heure(g[0].debut)} : la voix va très vite, vérifier la lisibilité."))
                break
        parle = [s for s in m.scenes if s.mots]
        if not m.groupes and parle:
            c.append(Constat(False, "La voix n'a pas de sous-titres : beaucoup de gens regardent sans le son. Ajouter « sous_titres »."))
    return c


def _votes(m) -> list[Constat]:
    """Le vote final : présent, à la fin, et assez long pour lire puis choisir."""
    c = []
    finals = [v for v in m.votes if not v[2].get("choisi")]
    if m.reglages.get("vote") and not finals:
        c.append(Constat(True, "Pas de vote : chaque vidéo doit finir par un choix A ou B (videos/reglages.json). Ajouter « vote »."))
    for debut, fin, d in finals:
        signes = sum(len(texte_nu(d.get(x, ""))) for x in ("question", "a", "b"))
        besoin, reste = signes / 17 + 1.5, (fin - debut) / m.ips
        if reste < besoin:
            c.append(Constat(True, f"« {d['id']} » reste {_heure(reste)} : il en faut {_heure(besoin)} pour lire et choisir. Allonger la scène « {d['scene']} » ou raccourcir."))
    if finals and finals[-1][1] < m.images - 3 * m.ips:
        c.append(Constat(False, f"Le vote s'arrête à {_heure(finals[-1][1] / m.ips)}, la vidéo à {_heure(m.duree)} : le mettre à la toute fin."))
    return c


def _contraste(m, e) -> list[Constat]:
    """Compare la couleur du texte à ce qui se trouve réellement derrière lui."""
    if e.style.fond:
        rapport = contraste(e.style.couleur, e.style.fond)
        return [] if rapport >= 3 else [Constat(True, f"« {e.id} » : texte et étiquette trop proches (contraste {rapport:.1f}, il faut 3).")]
    n = min(e.fin - 1, e.debut + max(1, (e.fin - e.debut) // 2))
    x0, y0, x1, y1 = (round(v) for v in e.boite)
    zone = m.image(n, textes=False).crop((max(0, x0), max(0, y0), min(m.l, x1), min(m.h, y1))).resize((24, 12), Image.BOX)
    teintes = np.asarray(zone).reshape(-1, 3)
    # Le texte doit se lire sur la plus grande partie du fond ; l'ombre portée aide un peu.
    rapports = sorted(contraste(e.style.couleur, t) for t in teintes)
    rapport = rapports[len(rapports) // 5] * (1.25 if e.style.ombre >= 0.4 else 1)
    if rapport < 3:
        return [Constat(True, f"« {e.id} » se lit mal sur son fond (contraste {rapport:.1f}, il faut 3). Mettre un style avec contour ou étiquette (« accroche », « bulle »), ou « assombrir » la scène.")]
    return []


def _noir_voulu(m, debut: float, fin: float) -> bool:
    """Vrai si le passage noir tombe dans des scènes où l'histoire éteint la lumière. Il peut déborder de 0,2 s sur les voisines."""
    if m is None:
        return False
    voulu = sum(max(0.0, min(fin, (s.debut + s.images) / m.ips) - max(debut, s.debut / m.ips)) for s in m.scenes if s.d.get("noir"))
    return voulu > 0 and fin - debut - voulu <= 0.2


def verifier_fichier(fichier: Path, attendu=None, mesures: dict | None = None) -> list[Constat]:
    """Vérifie le MP4 livré, tel que la plateforme le recevra."""
    c: list[Constat] = []
    infos = sonder(fichier)
    v, a = infos["video"], infos["audio"]
    if not v:
        return [Constat(True, "Le fichier ne contient pas de vidéo.")]
    if v["codec"] != "h264" or v["pixels"] != "yuv420p":
        c.append(Constat(True, f"Codec {v['codec']} / {v['pixels']} : les plateformes attendent H.264 en yuv420p."))
    if (v["largeur"], v["hauteur"]) not in FORMATS.values():
        c.append(Constat(attendu is not None and attendu.k == 1, f"Taille {v['largeur']}×{v['hauteur']} : brouillon, ou format non standard."))
    if infos["taille"] > 287 * 1024 * 1024:
        c.append(Constat(False, f"Fichier de {infos['taille'] / 1e6:.0f} Mo : trop lourd pour certaines applications."))
    if attendu is not None:
        if abs(infos["duree"] - attendu.duree) > 0.15:
            c.append(Constat(True, f"Durée {infos['duree']:.2f} s au lieu de {attendu.duree:.2f} s."))
        if v["images"] and v["images"] != attendu.images:
            c.append(Constat(True, f"{v['images']} images au lieu de {attendu.images}."))
    if not a:
        c.append(Constat(True, "Pas de piste son : certaines plateformes refusent le fichier."))
    rapport = executer([
        "ffmpeg", "-nostats", "-i", fichier, "-vf", "blackdetect=d=0.25:pix_th=0.06,freezedetect=n=0.0004:d=2.5",
        "-af", "ebur128=peak=true", "-f", "null", "-",
    ]).stderr.decode("utf-8", "replace")
    for debut, fin in ((float(a), float(b)) for a, b in re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", rapport)):
        if not _noir_voulu(attendu, debut, fin):
            c.append(Constat(True, f"Image noire de {_heure(debut)} à {_heure(fin)}. Voulue par l'histoire ? Mettre « noir »: true sur la scène."))
    for debut in re.findall(r"freeze_start: ([\d.]+)", rapport):
        c.append(Constat(False, f"Image figée pendant plus de 2,5 s à partir de {_heure(float(debut))}."))
    if a:
        lufs = re.findall(r"I:\s+(-?[\d.]+) LUFS", rapport)
        crete = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", rapport)
        niveau = float(lufs[-1]) if lufs else -70.0
        muette = niveau <= -60
        if muette:
            c.append(Constat(False, "La vidéo est muette : ajouter une musique ou une voix."))
        elif abs(niveau - CIBLE_LUFS) > 1.5:
            c.append(Constat(True, f"Volume moyen {niveau:.1f} LUFS, il faut environ {CIBLE_LUFS:.0f}."))
        if crete and not muette and float(crete[-1]) > -0.5:
            c.append(Constat(True, f"Crête à {crete[-1]} dB : risque de saturation."))
        if mesures is not None:
            mesures["lufs_final"], mesures["crete_finale"] = niveau, float(crete[-1]) if crete else None
    if mesures and mesures.get("ecart_voix_musique") is not None and mesures["ecart_voix_musique"] < 9:
        c.append(Constat(True, f"La voix n'est qu'à {mesures['ecart_voix_musique']:.0f} dB au-dessus de la musique : baisser « niveau » ou augmenter « attenuation »."))
    with open(fichier, "rb") as f:
        tete = f.read(4 * 1024 * 1024)
    if b"mdat" in tete and (b"moov" not in tete or tete.find(b"moov") > tete.find(b"mdat")):
        c.append(Constat(False, "Lecture différée : l'index est en fin de fichier (option faststart absente)."))
    return c


# --------------------------------------------------------------------------- planches

def dessiner_zones(image: Image.Image, m) -> Image.Image:
    """Montre ce que l'application cache : utile pour placer les textes."""
    calque = Image.new("RGBA", image.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(calque)
    haut, droite, bas, gauche = (v * m.k for v in MARGES[m.format])
    teinte = (217, 45, 37, 105)
    d.rectangle((0, 0, m.l, haut), fill=teinte)
    d.rectangle((0, m.h - bas, m.l, m.h), fill=teinte)
    d.rectangle((0, haut, gauche * 0.5, m.h - bas), fill=teinte)
    d.rectangle((m.l - droite * 0.5, haut, m.l, m.h - bas), fill=teinte)
    if m.format in ICONES:
        x, y = (v * m.k for v in ICONES[m.format])
        d.rectangle((x, y, m.l - droite * 0.5, m.h - bas), fill=teinte)
    return Image.alpha_composite(image.convert("RGBA"), calque).convert("RGB")


def planche(vues: list[tuple[str, Image.Image]], sortie: Path, largeur: int = 1400) -> Path:
    """Vignettes légendées, à regarder d'un coup d'œil."""
    if not vues:
        raise ErreurStudio("Aucune image à mettre sur la planche.")
    ratio = vues[0][1].height / vues[0][1].width
    colonnes = min(len(vues), 7 if ratio > 1.2 else 5 if ratio > 0.8 else 4)
    marge, legende = 10, 26
    l = (largeur - marge * (colonnes + 1)) // colonnes
    h = round(l * ratio)
    lignes = -(-len(vues) // colonnes)
    toile = Image.new("RGB", (largeur, lignes * (h + legende + marge) + marge), (24, 26, 40))
    d = ImageDraw.Draw(toile)
    p = police("Inter Bold", 16)
    for i, (nom, vue) in enumerate(vues):
        x, y = marge + (i % colonnes) * (l + marge), marge + (i // colonnes) * (h + legende + marge)
        toile.paste(vue.resize((l, h), Image.LANCZOS, reducing_gap=2), (x, y + legende))
        while p.getlength(nom) > l and len(nom) > 4:
            nom = nom[:-2] + "…" if not nom.endswith("…") else nom[:-3] + "…"
        d.text((x, y + 3), nom, font=p, fill=(255, 255, 255))
    sortie.parent.mkdir(parents=True, exist_ok=True)
    toile.save(sortie)
    return sortie


def planche_montage(m, sortie: Path, zones: bool = False, maximum: int = 28) -> Path:
    """Une vignette au cœur de chaque scène, plus une par texte qui apparaît."""
    instants = {0: "0.0 s accroche"}
    for s in m.scenes:
        n = s.debut + min(s.images - 1, max(round(0.4 * m.ips), s.images * 3 // 5))
        instants.setdefault(n, f"{n / m.ips:.1f} s {s.id}")
    for e in m.calques:
        n = min(e.fin - 1, e.debut + round(0.5 * m.ips))
        if all(abs(n - x) > 0.4 * m.ips for x in instants):
            instants[n] = f"{n / m.ips:.1f} s {e.id}"
    choisis = sorted(instants)
    if len(choisis) > maximum:
        choisis = [choisis[round(i * (len(choisis) - 1) / (maximum - 1))] for i in range(maximum)]
    vues = []
    for n in choisis:
        image = m.image(n)
        vues.append((instants[n], dessiner_zones(image, m) if zones else image))
    return planche(vues, sortie)


def planche_video(fichier: Path, sortie: Path, nombre: int = 14) -> Path:
    """Images réelles d'un fichier vidéo, réparties sur sa durée."""
    import io
    infos = sonder(fichier)
    if not infos["video"]:
        raise ErreurStudio(f"{fichier.name} ne contient pas d'image.")
    duree = infos["video"]["duree"]
    vues = []
    for i in range(nombre):
        t = duree * (i + 0.5) / nombre if i else 0.0
        brut = executer(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", fichier, "-frames:v", 1,
                         "-vf", "scale='min(720,iw)':-2", "-f", "image2pipe", "-c:v", "png", "-"]).stdout
        if brut:
            vues.append((f"{t:.1f} s", Image.open(io.BytesIO(brut)).convert("RGB")))
    return planche(vues, sortie)
