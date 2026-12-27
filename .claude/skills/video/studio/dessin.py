"""Plans dessinés : un SVG, animé ou non, devient un clip ou une image. Aucun crédit de génération."""
from __future__ import annotations

import concurrent.futures
import json
import os
import re
import tempfile
from pathlib import Path

from PIL import Image

from .commun import FORMATS, ErreurStudio, executer

INCLUSION = re.compile(r"<!--\s*inclure\s+([\w./-]+)\s*-->")
REGLAGE = r"<(?:svg|html|body)\b[^>]*\bdata-%s\s*=\s*[\"']([\d.]+)[\"']"
PAGE = ("<!doctype html><meta charset=\"utf-8\"><style>html,body{margin:0;background:#000;overflow:hidden}"
        "body>svg{display:block;width:100vw;height:100vh}</style>\n")
MORCEAU = 40  # images par processus : assez pour amortir le lancement du navigateur


def sources(dossier: Path) -> list[Path]:
    """Les plans dessinés d'un dossier. « _commun.svg » sert aux autres et ne se rend pas seul."""
    return sorted(p for p in dossier.glob("*") if p.suffix in (".svg", ".html") and p.name[0] not in "_.")


def composer(source: Path, parents: tuple[Path, ...] = ()) -> tuple[str, float]:
    """Le texte du plan, fichiers inclus compris, et la date du plus récent d'entre eux."""
    if source in parents:
        raise ErreurStudio(f"{source.name} s'inclut lui-même.")
    if not source.is_file():
        raise ErreurStudio(f"Dessin introuvable : {source}")
    date = source.stat().st_mtime

    def inserer(m: re.Match) -> str:
        nonlocal date
        texte, sa_date = composer(source.parent / m[1], (*parents, source))
        date = max(date, sa_date)
        return texte
    return INCLUSION.sub(inserer, source.read_text(encoding="utf-8")), date


class Plan:
    """Un plan dessiné et son fichier de sortie : MP4 si « data-duree » est donné, sinon PNG."""

    def __init__(self, source: Path):
        self.source = source
        self.texte, self.date = composer(source)
        self.duree, self.ips = self._reglage("duree", 0), self._reglage("ips", 30)
        self.images = max(1, round(self.duree * self.ips))
        self.sortie = source.with_suffix(".mp4" if self.images > 1 else ".png")

    def _reglage(self, nom: str, defaut: float) -> float:
        m = re.search(REGLAGE % nom, self.texte)
        return float(m[1]) if m else defaut

    @property
    def a_jour(self) -> bool:
        return self.sortie.is_file() and self.sortie.stat().st_mtime >= self.date


def _photographier(tache: dict) -> None:
    executer(["node", Path(__file__).with_suffix(".js"), json.dumps(tache)])


def dessiner(plans: list[Plan], format: str = "9:16", brouillon: bool = False) -> list[tuple[str, Image.Image]]:
    """Dessine les plans en parallèle. Renvoie des vues légendées : début, milieu et fin de chaque clip."""
    l, h = FORMATS[format]
    vues = []
    with tempfile.TemporaryDirectory() as temporaire:
        taches, dossiers = [], {}
        for p in plans:
            dossiers[p] = Path(temporaire) / p.source.stem
            dossiers[p].mkdir()
            page = p.source.with_name(f".{p.source.stem}.page.html")  # à côté : les chemins relatifs restent justes
            page.write_text((PAGE if p.source.suffix == ".svg" else "") + p.texte, encoding="utf-8")
            reperes = sorted({0, p.images // 2, p.images - 1})
            voulues = reperes if brouillon else list(range(p.images))
            echelle = 0.5 if brouillon else 1 if p.images > 1 else 1.5  # une image fixe sera zoomée au montage
            taches += [{"page": str(page), "dossier": str(dossiers[p]), "largeur": l, "hauteur": h, "echelle": echelle,
                        "ips": p.ips, "images": voulues[i:i + MORCEAU]} for i in range(0, len(voulues), MORCEAU)]
        try:
            with concurrent.futures.ThreadPoolExecutor(os.cpu_count() or 2) as equipe:
                list(equipe.map(_photographier, taches))
        finally:
            for t in taches:
                Path(t["page"]).unlink(missing_ok=True)
        for p in plans:
            photos = sorted(dossiers[p].glob("*.png"))
            for n in sorted({0, len(photos) // 2, len(photos) - 1}):
                numero = int(photos[n].stem)
                with Image.open(photos[n]) as vue:
                    vues.append((f"{p.source.stem} {numero / p.ips:.1f} s" if p.images > 1 else p.source.stem,
                                 vue.convert("RGB").resize((l // 2, h // 2), Image.LANCZOS)))
            if brouillon:
                continue
            if p.images == 1:
                with Image.open(photos[0]) as image:
                    image.convert("RGB").save(p.sortie)
            else:
                executer(["ffmpeg", "-v", "error", "-y", "-framerate", f"{p.ips:g}", "-i", dossiers[p] / "%05d.png",
                          "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2:out_color_matrix=bt709:out_range=tv,format=yuv420p",
                          "-c:v", "libx264", "-preset", "veryfast", "-crf", 12, "-colorspace", "bt709",
                          "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart", p.sortie])
    return vues
