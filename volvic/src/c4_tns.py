# Categorie 4 : TNS, micro-entreprise et loi Madelin (F17, F18)
# Code charge par volvic.py (fonctions de base.py).

# (activite, abattement, versement liberatoire,
#  seuil CA 2023-2025, seuil CA 2026-2028)
MI = (("Vente/hebergement BIC", .71, .01, 188700, 203100),
      ("Services BIC", .5, .017, 77700, 83600),
      ("Liberal BNC", .34, .022, 77700, 83600))

P = 48060   # PASS 2026

def c17():
    # F17 micro-entreprise (diapo 38)
    m = MI[cm("Activite", [x[0] for x in MI]) - 1]
    ca = num("Chiffre d'affaires")
    ch = num("Charges reelles (0=passer)")
    t = tx()
    a = min(max(ca * m[1], 305), ca)
    b = ca - a
    ok()
    rs("Abattement " + pc(m[1]), eu(a))
    rs("BENEFICE MICRO", eu(b))
    for y, k in (("2025", 3), ("26-28", 4)):
        print("Seuil " + y + " " + fm(m[k])
              + (" OK" if ca <= m[k] else " DEPASSE"))
    if ch:
        rs("Benefice reel", eu(ca - ch))
        print("-> " + ("REEL" if ca - ch < b else "MICRO")
              + " plus favorable")
    v = ca * m[2]
    rs("Versement lib. " + pc(m[2]), eu(v))
    rs("IR bareme (benef x TMI)", eu(b * t))
    print("-> " + ("VL" if v < b * t else "BAREME")
          + " moins cher")
    print("(VL : sous condition RFR)")

def c18():
    # F18 loi Madelin et PER TNS (diapos 53, 62)
    b = num("Benefice (avant cotis.)")
    v = num("Versements PER retraite")
    m = num("Cotis. Madelin prev/sante")
    t = tx()
    x = min(b, 8 * P)
    pl = max(.1 * x + .15 * max(x - P, 0), .1 * P)
    d = min(v, pl) + m
    e = min(d, b) * t
    ok()
    rs("Plafond PER TNS", eu(pl))
    rs("PER deductible", eu(min(v, pl)))
    rs("Total deduit", eu(d))
    rs("BENEFICE IMPOSABLE", eu(max(b - d, 0)))
    rs("Economie IR", eu(e))
    rs("Cout reel", eu(v + m - e))

L = (("Micro-entreprise", ("Benef = CA x (1 - abatt.)",
      "Vente 71%, serv. 50%, BNC 34%",
      "min 305 ; VL 1/1,7/2,2% CA"), c17),
     ("Madelin / PER TNS", ("Benef impos. = benef - cotis.",
      "Economie = deduction x TMI",
      "PER: 10% B + 15% (B - PASS)",
      "min 4 806, max 88 911 (2026)",
      "Madelin: plafonds non geres"), c18))
