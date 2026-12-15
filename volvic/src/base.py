# VOLVIC - Fiscalite du particulier
# Bareme 2026 (revenus 2025), NumWorks
# Menus : taper le numero puis EXE.
# EXE vide ou touche Retour = revenir.

class R(Exception):
    pass

# ---------- affichage (30 car./ligne) ----------
def fm(x, z=0, n=2):
    # 1234.5 -> "1 234,50" (z=1 : sans 0 final)
    s = ("%." + str(n) + "f") % abs(x)
    e, d = s.split(".")
    t = e[-3:]
    e = e[:-3]
    while e:
        t = e[-3:] + " " + t
        e = e[:-3]
    if z or d == "0" * n:
        d = d.rstrip("0")
    if d:
        t += "," + d
    if x < 0 and float(s):
        t = "-" + t
    return t

def eu(x):
    return fm(x) + " EUR"

def pc(t):
    return fm(t * 100, 1) + "%"

def rs(l, v):
    # ligne de resultat "libelle = valeur"
    s = l + " = " + v
    if len(s) > 29:
        print(l)
        s = "  = " + v
    print(s)

def ar(x):
    # arrondi a l'euro le plus proche
    return int(x + .5) if x >= 0 else -int(.5 - x)

def ok():
    print("--- Resultat ---")

# ---------- saisie ----------
def ask(l):
    if len(l) > 18:
        print(l)
        l = ""
    else:
        l += " "
    s = input(l + "? ").strip()
    if not s:
        raise R
    return s

def num(l, lo=0, hi=1e15):
    # nombre ; accepte "1,5" et "30000+5000"
    while 1:
        s = ask(l).replace(",", ".")
        try:
            v = float(s)
        except Exception:
            try:
                v = float(eval(s))
            except Exception:
                v = None
        if v is not None and lo <= v <= hi:
            return v
        print("Valeur invalide")

def ent(l, lo=0):
    while 1:
        v = num(l, lo, 99)
        if v == int(v):
            return int(v)
        print("Nombre entier")

def tx():
    # TMI : 30 ou 0,3 -> 0.3
    t = num("TMI en %", 0, 100)
    return t if t < 1 else t / 100

def yn(l):
    print(l + " ?")
    while 1:
        s = input("1=oui 0=non ? ").strip()
        if not s:
            raise R
        if s in ("0", "1"):
            return s == "1"

def cm(t, o):
    print(t)
    for i in range(len(o)):
        print(" " + str(i + 1) + " " + o[i])
    while 1:
        s = ask("Choix")
        if s.isdigit() and 0 < int(s) <= len(o):
            return int(s)
        print("Choix invalide")

# ---------- moteur de l'impot ----------
B = ((11600, 0), (29579, .11), (84577, .3),
     (181917, .41), (1e18, .45))

def ir1(q):
    # impot pour 1 part (bareme progressif)
    t = 0
    a = 0
    for h, r in B:
        if q > a:
            t += (min(q, h) - a) * r
        a = h
    return t

def tm(q):
    # TMI : taux de la tranche du dernier euro
    for h, r in B:
        if q <= h:
            return r

def brut(r, p, b):
    # impot brut avec plafonnement du QF :
    # 1 807 par demi-part au-dela de b parts
    i = ir1(r / p) * p
    j = ir1(r / b) * b - 3614 * (p - b)
    if p > b and j > i:
        return j, 1
    return i, 0

def dec(i, c):
    # decote : seul 897, couple 1 483
    d = (1483 if c else 897) - .4525 * i
    return min(max(d, 0), i)

def irn(r, p, s):
    # impot apres decote
    # s : 1 seul, 2 couple, 3 veuf avec enfants
    i = brut(r, p, 2 if s > 1 else 1)[0]
    return i - dec(i, s == 2)
