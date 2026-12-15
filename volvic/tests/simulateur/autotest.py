"""Genere les scripts d'autotest a executer SUR le firmware NumWorks.

Chaque script vtK.py (K = 1..8) contient :
  - volvic.py sans l'appel final main() ;
  - les scenarios de la categorie K, repris de tests/test_volvic.py ;
  - un petit moteur qui remplace print/input, rejoue les scenarios avec
    le vrai code de la calculatrice, puis affiche le bilan et la memoire
    libre (mesuree en remplissant le tas jusqu'a MemoryError).

Usage : python3 tests/simulateur/autotest.py DOSSIER_SORTIE
Le script genere tourne aussi sous CPython (sans les mesures memoire).
"""
import os
import sys

ICI = os.path.dirname(os.path.abspath(__file__))
VOLVIC = os.path.join(ICI, "..", "..", "volvic.py")

MOTEUR = '''
try:
    import sys
    CPY = sys.implementation.name == "cpython"
except ImportError:
    CPY = 0
P = print
IN = input
O = []
I = []
def _p(*a):
    O.append(" ".join([str(x) for x in a]))
def _i(s=""):
    v = I.pop(0) if I else ""
    O.append(s + v)
    return v
def _mem():
    # Ko libres : nombre de blocs de 1 000 octets allouables
    if CPY:
        return -1
    l = []
    try:
        while 1:
            l.append(" " * 1000)
    except MemoryError:
        pass
    n = len(l)
    l = None
    return n
def _test(k):
    global print, input, O, I
    m0 = _mem()
    print = _p
    input = _i
    L = charge(k)
    nb = 0
    bad = []
    for s in T.split("\\n"):
        if not s:
            continue
        f = s.split("|")
        n = int(f[1])
        O = []
        I = f[2].split("~") + [""]
        try:
            run(L[n - CATS[k][1]], n)
        except Exception as e:
            O.append("EXCEPTION " + repr(e))
        t = "\\n".join(O)
        tn = t.replace("\\n  = ", " = ")
        pb = [a for a in f[3].split("~") if a and a not in tn]
        pb += [a for a in f[4].split("~") if a and a in t]
        if I:
            pb.append("saisies restantes")
        nb += 1
        if pb:
            bad.append((f[0], pb[0]))
    m1 = _mem()
    L = None
    # marge a la compilation : on retire x Ko (lest) puis on recompile
    x = 0
    ok = -1
    lim = ""
    while not CPY and x <= 60:
        try:
            b = [" " * 1000 for j in range(x)]
        except MemoryError:
            b = None
            lim = "place"
            break
        try:
            charge(k)
            ok = x
        except Exception as e:
            lim = "compile"
        b = None
        if lim:
            break
        x += 2
    print = P
    input = IN
    P("== " + CATS[k][0])
    P("Scenarios OK : %d/%d" % (nb - len(bad), nb))
    for a, b in bad:
        P("ECHEC " + a[:23])
        P(" " + b[:28])
    if not CPY:
        P("Libre au menu : %d Ko" % m0)
        P("Libre categorie : %d Ko" % m1)
        P("Compile OK a -%d Ko" % ok)
        P("(arret : %s)" % lim)
    P("FIN TEST %d" % (k + 1))
'''


MESURE = '''
def _mem():
    l = []
    try:
        while 1:
            l.append(" " * 1000)
    except MemoryError:
        pass
    n = len(l)
    l = None
    return n
print("Libre au menu : %d Ko" % _mem())
for k in range(8):
    L = charge(k)
    m = _mem()
    L = None
    print("C%d %s : %d Ko" % (k + 1, CATS[k][0][:14], m))
print("FIN MESURE")
'''


def scenarios():
    sys.path.insert(0, os.path.join(ICI, ".."))
    import test_volvic as tv
    liste = []

    def collecte(nom, n, saisies, attendus, absents=()):
        liste.append((nom, n, [str(s) for s in saisies], list(attendus), list(absents)))
    tv.verifie = collecte
    out = sys.stdout
    sys.stdout = open(os.devnull, "w")
    try:
        tv.test_calculateurs()
    finally:
        sys.stdout = out
    return liste, tv.NS["CATS"]


def generer(dossier):
    os.makedirs(dossier, exist_ok=True)
    code = open(VOLVIC, encoding="utf-8").read()
    assert code.rstrip().endswith("main()")
    code = code.rstrip()[:-len("main()")].rstrip() + "\n"
    liste, cats = scenarios()
    fichiers = []
    for k in range(len(cats)):
        deb = cats[k][1]
        fin = cats[k + 1][1] if k + 1 < len(cats) else 37
        lignes = []
        for nom, n, s, a, b in liste:
            if deb <= n < fin:
                champs = [nom, str(n), "~".join(s), "~".join(a), "~".join(b)]
                for c in champs:
                    assert "|" not in c and "'''" not in c and "\\" not in c, c
                for x in s + a + b:
                    assert "~" not in x, x
                lignes.append("|".join(champs))
        src = (code + "T = '''" + "\n".join(lignes) + "'''\n" + MOTEUR
               + "_test(%d)\n" % k)
        f = os.path.join(dossier, "vt%d.py" % (k + 1))
        with open(f, "w", encoding="utf-8", newline="\n") as h:
            h.write(src)
        fichiers.append((f, len(lignes), len(src.encode("utf-8"))))
    f = os.path.join(dossier, "vmem.py")
    with open(f, "w", encoding="utf-8", newline="\n") as h:
        h.write(code + MESURE)
    fichiers.append((f, 0, os.path.getsize(f)))
    return fichiers


if __name__ == "__main__":
    for f, n, t in generer(sys.argv[1] if len(sys.argv) > 1 else "autotest"):
        print("%s : %d scenarios, %d octets" % (f, n, t))
