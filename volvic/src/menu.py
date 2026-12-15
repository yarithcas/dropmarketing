
# ---------- menus ----------
# (categorie, numero de sa 1re formule)
CATS = (("Foyer et parts", 1), ("Calcul de l'IR", 4),
        ("Salaires et frais", 10), ("TNS et Madelin", 17),
        ("Placements, plus-values", 19),
        ("Revenus fonciers", 24),
        ("Charges deductibles", 26),
        ("Reductions et credits", 29))

def charge(k):
    # compile le code de la categorie k
    # seulement quand on l'ouvre (memoire)
    g = dict(globals())
    exec(CODE[k], g)
    return g["L"]

def run(c, n):
    # page d'un calculateur : titre, formule,
    # saisies, resultat
    while 1:
        print("")
        print("F" + str(n) + " " + c[0])
        for x in c[1]:
            print(x)
        try:
            c[2]()
        except R:
            return
        if input("1=refaire EXE=menu ? ").strip() != "1":
            return

def menu(t, it, q):
    while 1:
        print("")
        print("== " + t)
        for i in range(len(it)):
            print(str(i + 1) + " " + it[i][0])
        s = input("Choix (EXE=" + q + ") ? ").strip()
        if not s:
            return 0
        if s.isdigit() and 0 < int(s) <= len(it):
            return int(s)
        print("Choix invalide")

def main():
    while 1:
        k = menu("VOLVIC - Fiscalite 2026", CATS, "quitter")
        if not k:
            print("Au revoir ! Pour relancer :")
            print("executer volvic.py")
            return
        L = charge(k - 1)
        while 1:
            j = menu(CATS[k - 1][0], L, "retour")
            if not j:
                break
            run(L[j - 1], CATS[k - 1][1] + j - 1)
        L = None
