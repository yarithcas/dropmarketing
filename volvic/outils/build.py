"""Assemble les sources de src/ en un seul fichier volvic.py pour la NumWorks.

Pourquoi un assemblage ? La NumWorks compile un script entier d'un coup et
manque de memoire au-dela d'environ 12 Ko de code (MemoryError mesuree sur
le simulateur officiel). volvic.py contient donc :
  - le code commun (src/base.py) et les menus (src/menu.py), compiles au
    lancement ;
  - le code de chaque categorie (src/c1_*.py ... src/c8_*.py) sous forme de
    texte, compile seulement quand on ouvre la categorie (charge()).

Usage :  python3 outils/build.py          -> ecrit volvic.py
         python3 outils/build.py --check  -> verifie que volvic.py est a jour
"""
import glob
import os
import sys

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(RACINE, "src")
SORTIE = os.path.join(RACINE, "volvic.py")


def lire(nom):
    with open(os.path.join(SRC, nom), encoding="utf-8") as f:
        return f.read()


def compacter(code):
    """Retire commentaires et lignes vides et reduit l'indentation : ce
    texte reste en memoire sur la calculatrice, chaque octet compte.
    (Sans chaine multiligne ni antislash, l'indentation des lignes de
    continuation entre parentheses n'a pas d'importance.)"""
    lignes = []
    for l in code.split("\n"):
        if not l.strip() or l.strip().startswith("#"):
            continue
        if "'''" in l or "\\" in l:
            raise ValueError("caractere interdit dans le code d'une categorie : " + l)
        # commentaire en fin de ligne (hors chaine) : simple controle
        if "#" in l and l.count('"') % 2 == 0 and l.split("#")[0].count('"') % 2 == 0:
            l = l.split("#")[0].rstrip()
        # indentation 4 espaces -> 1 espace : ~2 Ko de memoire en moins
        n = len(l) - len(l.lstrip(" "))
        lignes.append(" " * ((n + 3) // 4) + l.lstrip(" "))
    return "\n".join(lignes)


def assembler():
    cats = sorted(glob.glob(os.path.join(SRC, "c[1-8]_*.py")))
    assert len(cats) == 8, cats
    parts = [lire("base.py").rstrip(), lire("menu.py").rstrip(), "",
             "# Code des 8 categories : compile a la demande",
             "# par charge(). Sources lisibles : dossier src/.",
             "CODE = ("]
    for c in cats:
        with open(c, encoding="utf-8") as f:
            parts.append("'''" + compacter(f.read()) + "''',")
    parts.append(")")
    parts.append("")
    parts.append("main()")
    return "\n".join(parts) + "\n"


def main():
    contenu = assembler()
    if "--check" in sys.argv:
        actuel = open(SORTIE, encoding="utf-8").read() if os.path.exists(SORTIE) else ""
        if actuel != contenu:
            print("volvic.py n'est pas a jour : lancer python3 outils/build.py")
            sys.exit(1)
        print("volvic.py est a jour")
        return
    with open(SORTIE, "w", encoding="utf-8", newline="\n") as f:
        f.write(contenu)
    print("volvic.py ecrit : %d octets" % len(contenu.encode("utf-8")))


if __name__ == "__main__":
    main()
