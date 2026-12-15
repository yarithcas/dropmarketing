# Categorie 7 : charges deductibles et PER (F26 a F28)
# Code charge par volvic.py (fonctions de base.py).

def c26():
    # F26 pension alimentaire (diapo 52)
    k = cm("Beneficiaire", ("Enfant majeur",
                            "Ex-conjoint (jugement)",
                            "Ascendant"))
    h = k != 2 and yn("Heberge chez vous")
    m = num("Autres frais/versements" if h else "Montant verse")
    if h:
        m += 4075
    if k == 1:
        m = min(m, 6855)
    t = tx()
    ok()
    rs("DEDUCTION", eu(m))
    rs("Economie IR", eu(m * t))
    if k == 2:
        print("Imposable chez l'ex-conjoint")

def c27():
    # F27 PER individuel d'un salarie (diapo 53)
    y = cm("Versements", ("2025 (declares en 2026)",
                          "2026 (declares en 2027)"))
    mn, mx = ((4637, 37094), (4710, 37680))[y - 1]
    r = num("Revenus pro N-1 (nets)")
    v = num("Versement PER")
    t = tx()
    p = min(max(r * .1, mn), mx)
    d = min(v, p)
    ok()
    rs("Plafond", eu(p))
    rs("Deductible", eu(d))
    rs("Economie IR", eu(d * t))
    rs("COUT REEL", eu(v - d * t))

def c28():
    # F28 enfant majeur : rattachement ou pension (diapo 54)
    r = num("RNI des parents")
    s = cm("Parents", ("Seul", "Couple"))
    p = num("Parts sans l'enfant", s, 99)
    x = (.5, 1)[cm("L'enfant compte pour",
                   ("1/2 part (1er/2e)",
                    "1 part (3e et +)")) - 1]
    u = yn("Etudes superieures")
    e = num("Revenus de l'enfant")
    v = min(num("Pension versee"), 6855)
    a = max(irn(r + e, p + x, s) - (183 if u else 0), 0)
    b = irn(r - v, p, s)
    ok()
    rs("Impot rattachement", eu(a))
    rs("Impot pension", eu(b))
    print("-> " + ("PENSION" if b < a else "RATTACHEMENT"))
    rs("Gain", eu(abs(a - b)))

L = (("Pension alimentaire", ("Enfant majeur <= 6 855 EUR",
      "(forfait 4 075 si heberge)",
      "Ex-conjoint/ascendant: libre",
      "Economie = deduction x TMI"), c26),
     ("PER salarie", ("Plafond = 10% revenus N-1",
      "2025: 4 637 a 37 094",
      "2026: 4 710 a 37 680",
      "Cout = versement x (1-TMI)"), c27),
     ("Rattachement ou pension", ("Rattach.: +1/2 part (1 si 3e)",
      "<=1 807/demi-part, +183 sup.",
      "Pension <=6 855 x TMI parents"), c28))
