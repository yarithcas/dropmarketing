# Categorie 2 : calcul de l'impot sur le revenu (F4 a F9)
# Code charge par volvic.py (fonctions de base.py).

SIT = ("Seul (celib., divorce)",
       "Couple (marie, pacse)",
       "Veuf avec enfants")

def fin(i, rd, cr):
    # reductions (excedent perdu), seuil de 61,
    # puis credits (excedent rembourse)
    n = max(i - rd, 0)
    rs("Apres reductions", eu(n))
    if rd > i:
        rs("Reduc. perdues", eu(rd - i))
    if n < 61:
        print("< 61 EUR : non recouvre")
        n = 0
    n = ar(n - cr)
    if n >= 0:
        rs("IMPOT A PAYER", eu(n))
    else:
        rs("REMBOURSEMENT", eu(-n))

def c4():
    # F4 bareme et TMI (diapo 22)
    r = num("Revenu net imposable")
    p = num("Nombre de parts", 1, 99)
    q = r / p
    ok()
    rs("QF", eu(q))
    a = 0
    for h, t in B:
        if q > a:
            rs(" tranche " + pc(t),
               eu((min(q, h) - a) * t))
        a = h
    i = ir1(q)
    rs("Impot 1 part", eu(i))
    rs("x " + fm(p, 1) + " parts", eu(i * p))
    rs("TMI", pc(tm(q)))
    print("(avant plafonnement QF)")

def c5():
    # F5 methode en 6 etapes (diapos 23, 26)
    g = num("Revenus nets categoriels")
    c = num("Charges deductibles")
    s = cm("Situation", SIT)
    p = num("Nombre de parts", 2 if s > 1 else 1, 99)
    rd = num("Reductions d'impot")
    cr = num("Credits d'impot")
    r = max(g - c, 0)
    i, f = brut(r, p, 2 if s > 1 else 1)
    d = dec(i, s == 2)
    ok()
    rs("1 RBG", eu(g))
    rs("2 RNI", eu(r))
    rs("3 QF", eu(r / p))
    rs("  TMI", pc(tm(r / p)))
    rs("4 Impot brut", eu(i))
    if f:
        print("  (plafonnement QF)")
    rs("5 Decote", eu(d))
    rs("  Apres decote", eu(i - d))
    print("6 Impot net :")
    fin(i - d, rd, cr)

def c6():
    # F6 plafonnement du quotient familial
    r = num("Revenu net imposable")
    s = cm("Situation", ("Seul (base 1 part)",
                         "Couple (base 2 parts)"))
    p = num("Nombre de parts", s, 99)
    i = ir1(r / p) * p
    j = ir1(r / s) * s
    l = 3614 * (p - s)
    ok()
    rs("Impot " + fm(p, 1) + " parts", eu(i))
    rs("Impot " + str(s) + " part(s)", eu(j))
    rs("Avantage QF", eu(j - i))
    rs("Plafond", eu(l))
    if j - i > l:
        print("Avantage plafonne !")
        i = j - l
    rs("IMPOT BRUT", eu(i))

def c7():
    # F7 decote (montants diapo 63)
    i = num("Impot brut")
    s = cm("Situation", ("Seul", "Couple"))
    d = dec(i, s == 2)
    ok()
    print("Si impot < " + eu((897, 1483)[s - 1] / .4525))
    rs("Decote", eu(d))
    rs("IMPOT APRES DECOTE", eu(i - d))

def c8():
    # F8 seuil de recouvrement (diapo 15)
    i = num("Impot avant credits")
    ok()
    if i < 61:
        print("NON mis en recouvrement")
        print("(credits restitues)")
    else:
        print("Mis en recouvrement")
        rs("A payer", eu(ar(i)))

def c9():
    # F9 reductions puis credits (diapo 56, exercice 12)
    i = num("Impot apres decote")
    rd = num("Reductions d'impot")
    cr = num("Credits d'impot")
    n = num("Niches plafonnees (0=passer)")
    ok()
    fin(i, rd, cr)
    if n > 10000:
        print("! Niches > 10 000 EUR")
        rs("Excedent perdu", eu(n - 10000))

L = (("Bareme et TMI", ("QF = RNI / parts",
      "0% <=11 600 ; 11% <=29 579",
      "30% <=84 577 ; 41% <=181 917",
      "45% au-dela"), c4),
     ("IR complet (6 etapes)", ("RBG = somme revenus nets",
      "RNI = RBG - charges deduc.",
      "QF = RNI / parts -> bareme",
      "x parts, plafond QF, decote",
      "- reductions - credits"), c5),
     ("Plafonnement du QF", ("Avantage <= 1 807 EUR par",
      "demi-part au-dela de 1 part",
      "(seul) ou 2 parts (couple)"), c6),
     ("Decote", ("Seul: 897 - 45,25% x impot",
      "Couple: 1 483 - 45,25% x imp."), c7),
     ("Seuil de 61 EUR", ("Impot < 61 EUR : pas mis",
      "en recouvrement (credits",
      "d'impot restitues)"), c8),
     ("Reductions puis credits", ("Impot - reductions (>= 0)",
      "puis - credits (excedent",
      "rembourse) ; niches 10 000"), c9))
