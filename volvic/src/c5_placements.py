# Categorie 5 : placements et plus-values (F19 a F23)
# Code charge par volvic.py (fonctions de base.py).

def c19():
    # F19 PFU (diapos 41, 43)
    m = num("Revenu brut")
    s = (.186, .172)[cm("Prelevements sociaux",
                        ("18,6% (2026)",
                         "17,2% (AV, PEL, 2025)")) - 1]
    ok()
    rs("IR 12,8%", eu(m * .128))
    rs("PS " + pc(s), eu(m * s))
    rs("PFU " + pc(.128 + s), eu(m * (.128 + s)))
    rs("NET PERCU", eu(m * (1 - .128 - s)))

def rcm(ab):
    # F20 interets (ab=0) / F21 dividendes (ab=0,4)
    # (diapos 44 a 46)
    m = num("Montant brut")
    t = tx()
    f = m * .314
    i = m * (1 - ab) * t
    s = m * .186
    c = m * .068 * t
    g = i + s - c
    ok()
    rs("PFU 31,4%", eu(f))
    if ab:
        rs("Base IR (60%)", eu(m * .6))
    rs("IR bareme", eu(i))
    rs("PS 18,6%", eu(s))
    rs("CSG deduc. N+1", "-" + eu(c))
    rs("Total bareme", eu(g))
    print("-> " + ("BAREME" if g < f else "PFU") + " plus favorable")
    rs("Ecart", eu(abs(f - g)))
    print("(option globale RCM + PV)")

def c22():
    # F22 plus-values mobilieres (diapo 47)
    v = num("Prix de cession")
    v -= num("Prix d'acquisition")
    v -= num("Moins-values a imputer")
    if v <= 0:
        ok()
        rs("MOINS-VALUE", eu(-v))
        print("Reportable 10 ans")
        return
    t = tx()
    a = 0
    if yn("Titres achetes avant 2018"):
        y = num("Duree detention (ans)", 0, 200)
        a = .65 if y >= 8 else .5 if y >= 2 else 0
    i = v * (1 - a) * t
    s = v * .186
    ok()
    rs("PLUS-VALUE", eu(v))
    rs("PFU 31,4%", eu(v * .314))
    if a:
        rs("Abattement " + pc(a), eu(v * a))
    rs("IR bareme", eu(i))
    rs("PS 18,6%", eu(s))
    rs("Total bareme", eu(i + s))
    print("-> " + ("BAREME" if i + s < v * .314 else "PFU")
          + " plus favorable")

def c23():
    # F23 CSG deductible (diapo 52)
    m = num("Revenus au bareme")
    t = tx()
    ok()
    rs("CSG deductible", eu(m * .068))
    rs("Economie IR N+1", eu(m * .068 * t))

L = (("PFU (flat tax)", ("PFU = 12,8% IR + 18,6% PS",
      "= 31,4% (PS 17,2% avant",
      "2026 et AV, PEL/CEL)"), c19),
     ("Interets: PFU ou bareme", ("PFU = 31,4% x montant",
      "Bareme = TMI + 18,6% PS",
      "- 6,8% x TMI (CSG deduc.)"), lambda: rcm(0)),
     ("Dividendes: PFU/bareme", ("PFU = 31,4% x montant",
      "Bareme = 60% x TMI (abatt.",
      "40%) + 18,6% PS sur le brut",
      "- 6,8% x TMI (CSG deduc.)"), lambda: rcm(.4)),
     ("Plus-values mobilieres", ("PV = cession - acquisition",
      "- moins-values (10 ans)",
      "PFU 31,4% ou TMI + 18,6%",
      "Avant 2018: abatt. 50%/65%"), c22),
     ("CSG deductible", ("CSG deduc. = 6,8% x revenus",
      "imposes au bareme",
      "Eco N+1 = CSG deduc. x TMI"), c23))
