# Categorie 8 : reductions et credits d'impot (F29 a F36)
# Code charge par volvic.py (fonctions de base.py).

def c29():
    # F29 deduction, reduction ou credit (diapo 56)
    m = num("Montant de l'avantage")
    t = tx()
    i = num("Impot avant avantage")
    print("--- Economie ---")
    rs("Deduction", eu(m * t))
    rs("Reduction", eu(min(m, i)))
    if m > i:
        rs("  perdu", eu(m - i))
    rs("Credit", eu(m))
    if m > i:
        rs("  dont rembourse", eu(m - i))

def c30():
    # F30 dons (diapo 57) ; la part a 75 % n'entre
    # pas dans la limite de 20 %
    r = num("Revenu imposable")
    a = num("Dons aide personnes")
    p = 2000 if a and yn("Dons apres le 14/10/2025") else 1000
    g = num("Dons interet general")
    b = min(a, p)
    g += a - b
    h = min(g, r * .2)
    ok()
    rs("Reduction 75%", eu(b * .75))
    rs("Reduction 66%", eu(h * .66))
    rs("TOTAL REDUCTION", eu(b * .75 + h * .66))
    if g > h:
        rs("Hors limite 20%", eu(g - h))
        print("(reportable 5 ans)")

def c31():
    # F31 frais de scolarite
    x = ent("Collegiens") * 61 + ent("Lyceens") * 153
    x += ent("Etudiants (superieur)") * 183
    ok()
    rs("REDUCTION", eu(x))

def c32():
    # F32 hebergement en EHPAD
    b = min(num("Depenses (1 personne)"), 10000)
    ok()
    rs("Base retenue", eu(b))
    rs("REDUCTION 25%", eu(b * .25))

def c33():
    # F33 investissement au capital de PME
    v = num("Versements au capital")
    s = cm("Situation", ("Seul", "Couple"))
    t = (.18, .25)[cm("Taux", ("18%", "25%")) - 1]
    b = min(v, 12000 * s)
    ok()
    rs("Base retenue", eu(b))
    rs("REDUCTION", eu(b * t))

def c34():
    # F34 emploi d'un salarie a domicile (diapo 58)
    d = num("Depenses (aides deduites)")
    p = min(12000 + 1500 * ent("Enfants + pers. > 65 ans"), 15000)
    ok()
    rs("Plafond", eu(p))
    rs("CREDIT 50%", eu(min(d, p) * .5))

def c35():
    # F35 garde d'enfant de moins de 6 ans (diapo 58)
    n = ent("Enfants de moins de 6 ans", 1)
    f = num("Frais de garde")
    b = min(max(f - num("Aides percues (CMG...)"), 0), 3500 * n)
    ok()
    rs("Base retenue", eu(b))
    rs("CREDIT 50%", eu(b * .5))

def c36():
    # F36 cotisations syndicales (diapo 58)
    c = num("Cotisations syndicales")
    ok()
    rs("CREDIT 66%", eu(c * .66))

L = (("Deduc./reduction/credit", ("Deduction: eco = M x TMI",
      "Reduction: <= impot (perdu)",
      "Credit: excedent rembourse",
      "Niches: plafond 10 000/an"), c29),
     ("Dons", ("66% (<= 20% rev. imposable)",
      "75% aide aux personnes",
      "<=1 000 (2 000 des 14/10/25)"), c30),
     ("Frais de scolarite", ("College 61, lycee 153,",
      "superieur 183 EUR / enfant"), c31),
     ("EHPAD", ("25% des depenses retenues",
      "<= 10 000 EUR par personne"), c32),
     ("Capital de PME", ("18% a 25% des versements",
      "<=12 000 seul, 24 000 couple"), c33),
     ("Emploi a domicile", ("Credit 50% des depenses",
      "plafond 12 000 + 1 500/enf.",
      "(max 15 000)"), c34),
     ("Garde enfant < 6 ans", ("Credit 50% (frais - aides)",
      "<= 3 500 EUR par enfant"), c35),
     ("Cotisations syndicales", ("Credit 66% des cotisations",), c36))
