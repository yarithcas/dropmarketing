# Categorie 3 : salaires, pensions et frais (F10 a F16)
# Code charge par volvic.py (fonctions de base.py).

def d10(s):
    # deduction 10 % : min 509, max 14 555
    return min(max(s * .1, 509), 14555, s)

# bareme km : (d<=5000, 5001-20000 : d x b + c, >20000)
K = ((.529, .316, 1065, .37), (.606, .34, 1330, .407),
     (.636, .357, 1395, .427), (.665, .374, 1457, .447),
     (.697, .394, 1515, .47))

def km(v, d, e):
    a, b, c, f = K[min(max(int(v), 3), 7) - 3]
    if d <= 5000:
        x = d * a
        t = "d x " + fm(a, 0, 3)
    elif d <= 20000:
        x = d * b + c
        t = "d x " + fm(b, 0, 3) + " + " + fm(c)
    else:
        x = d * f
        t = "d x " + fm(f, 0, 3)
    if e:
        x *= 1.2
        t += " (+20%)"
    return x, t

def c10():
    # F10 exonerations apprentis, stages, etudiants
    t = cm("Revenu", ("Salaire d'apprenti",
                      "Gratification de stage",
                      "Job etudiant",
                      "Heures supplementaires"))
    m = num("Montant percu")
    s = (21622, 21622, 5405, 7500)[t - 1]
    if t == 3 and num("Age au 1er janvier", 0, 150) >= 26:
        s = 0
        print("26 ans ou + : pas d'exo.")
    e = min(m, s)
    ok()
    rs("Exonere", eu(e))
    rs("Imposable", eu(m - e))
    if t < 4:
        rs("Net apres 10%", eu(m - e - d10(m - e)))

def c11():
    # F11 deduction forfaitaire de 10 %
    s = num("Salaire net imposable")
    d = d10(s)
    ok()
    rs("10% du salaire", eu(s * .1))
    rs("Deduction retenue", eu(d))
    rs("REVENU NET", eu(s - d))

def c12():
    # F12 abattement de 10 % sur les pensions
    p = num("Pensions du foyer")
    a = min(p * .1, 4439)
    ok()
    rs("Abattement", eu(a))
    rs("PENSIONS NETTES", eu(p - a))

def c13():
    # F13 distance annuelle (diapo 33)
    a = num("Distance aller (km)")
    j = num("Jours travailles", 0, 366)
    ok()
    if a > 40:
        rs("Sans limite", fm(a * 2 * j) + " km")
        print("Aller limite a 40 km")
        a = 40
    rs("DISTANCE ANNUELLE", fm(a * 2 * j) + " km")

def c14():
    # F14 bareme kilometrique (diapo 33)
    v = num("Puissance (CV)", 1, 99)
    d = num("Distance annuelle (km)")
    x, t = km(v, d, yn("Vehicule electrique"))
    ok()
    print(t)
    rs("FRAIS KM", eu(x))

def c15():
    # F15 frais de repas (diapo 32)
    c = num("Cout d'un repas")
    n = num("Nombre de repas")
    u = max(c - 5.45, 0)
    ok()
    rs("Deductible/repas", eu(u))
    rs("FRAIS DE REPAS", eu(u * n))

def c16():
    # F16 10 % ou frais reels (exercice 5)
    s = num("Salaire net imposable")
    a = min(num("Distance aller (km)"), 40)
    j = num("Jours travailles", 0, 366)
    k = 0
    if a * j:
        k = km(num("Puissance (CV)", 1, 99), a * 2 * j,
               yn("Vehicule electrique"))[0]
    o = num("Autres frais reels")
    r = k + o
    d = d10(s)
    ok()
    rs("Distance", fm(a * 2 * j) + " km")
    rs("Frais km", eu(k))
    rs("Total frais reels", eu(r))
    rs("Deduction 10%", eu(d))
    print("-> " + ("FRAIS REELS" if r > d else "DEDUCTION 10%"))
    rs("Gain", eu(abs(r - d)))
    rs("Revenu imposable", eu(s - max(r, d)))

L = (("Exonerations etudiants", ("Apprenti/stage: 21 622",
      "Job etudiant <26 ans: 5 405",
      "Heures sup: 7 500 EUR/an"), c10),
     ("Deduction 10% salaires", ("10% du net imposable",
      "min 509, max 14 555 EUR",
      "(par salarie)"), c11),
     ("Abattement 10% pensions", ("10% des pensions",
      "plafond 4 439 EUR / foyer",
      "(min/pensionne non gere)"), c12),
     ("Distance annuelle", ("d = aller x 2 x jours",
      "aller limite a 40 km",
      "(sauf justification)"), c13),
     ("Bareme kilometrique", ("d<=5000: d x a",
      "5001-20000: d x b + c",
      ">20000: d x e ; elec. +20%"), c14),
     ("Frais de repas", ("(cout repas - 5,45) x nb",), c15),
     ("10% ou frais reels", ("Frais reels = km + autres",
      "contre 10% (509 a 14 555)",
      "-> on garde le plus eleve"), c16))
