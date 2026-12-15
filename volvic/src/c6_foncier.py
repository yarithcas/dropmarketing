# Categorie 6 : revenus fonciers (F24, F25)
# Code charge par volvic.py (fonctions de base.py).

def c24():
    # F24 micro-foncier ou regime reel (diapo 49)
    l = num("Loyers bruts annuels")
    c = num("Charges reelles")
    t = tx() + .172
    r = l - c
    ok()
    if l:
        rs("Charges/loyers", pc(c / l))
    if l <= 15000:
        rs("Micro : base 70%", eu(l * .7))
        rs("  cout IR+PS", eu(l * .7 * t))
    else:
        print("Micro impossible (>15 000)")
    rs("Reel : base", eu(r))
    if r < 0:
        print("  deficit : voir calcul 2")
    rs("  cout IR+PS", eu(max(r, 0) * t))
    if l <= 15000:
        print("-> " + ("REEL" if r < l * .7 else "MICRO")
              + " plus favorable")

def c25():
    # F25 deficit foncier (diapo 50)
    l = num("Loyers bruts")
    i = num("Interets d'emprunt")
    r = l - i - num("Autres charges")
    if r >= 0:
        ok()
        rs("REVENU FONCIER", eu(r))
        return
    p = 21400 if yn("Renovation energetique") else 10700
    t = tx()
    # les loyers absorbent d'abord les interets ;
    # la part due aux interets reste sur le foncier
    g = min(-r - max(i - l, 0), p)
    ok()
    rs("Deficit foncier", eu(-r))
    rs("Impute rev. global", eu(g))
    rs("Report 10 ans", eu(-r - g))
    rs("Economie IR", eu(g * t))
    print("(PS non reduits)")

L = (("Micro-foncier ou reel", ("Micro (loyers <= 15 000):",
      "base = loyers x 70%",
      "Reel: loyers - charges",
      "Cout = base x (TMI + 17,2%)"), c24),
     ("Deficit foncier", ("Deficit hors interets sur",
      "rev. global <= 10 700",
      "(21 400 renov. energetique)",
      "Reste: report 10 ans foncier",
      "Charges: +20 EUR par local"), c25))
