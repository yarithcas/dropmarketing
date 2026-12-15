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

# Code des 8 categories : compile a la demande
# par charge(). Sources lisibles : dossier src/.
CODE = (
'''def c1():
 s = cm("Situation", ("Celibataire/divorce",
       "Marie/pacse", "Veuf"))
 e = ent("Enfants a charge exclusive")
 a = ent("Enfants en alternance")
 i = s == 1 and e + a > 0 and yn("Parent isole")
 b = 2 if s == 2 or (s == 3 and e + a) else 1
 k = 0
 for j in range(e + a):
  v = .5 if j < 2 else 1
  k += v / 2 if j >= e else v
 ok()
 rs("Parts de base", fm(b, 1))
 rs("Enfants", "+" + fm(k, 1))
 p = b + k
 if i:
  v = .5 if e else .25
  rs("Parent isole", "+" + fm(v, 1))
  p += v
 rs("NOMBRE DE PARTS", fm(p, 1))
def c2():
 a = num("Age au 1er janvier", 0, 150)
 if a < 21:
  m = "moins de 21 ans"
 elif a < 25 and yn("Poursuit des etudes"):
  m = "etudiant < 25 ans"
 elif yn("Invalide"):
  m = "invalide"
 else:
  m = ""
 ok()
 if m:
  print("Rattachement POSSIBLE")
  print("(" + m + ")")
  print("Ses revenus s'ajoutent")
  print("a ceux du foyer.")
 else:
  print("Rattachement IMPOSSIBLE")
  print("Voir pension alimentaire")
def c3():
 r = (yn("Foyer/sejour >183 j en FR")
   or yn("Activite principale en FR")
   or yn("Centre interets eco. FR"))
 ok()
 if r:
  print("RESIDENT fiscal francais")
  print("Obligation illimitee :")
  print("revenus FR + etrangers")
  print("(etrangers : form. 2047)")
 else:
  print("NON-RESIDENT")
  print("Obligation limitee :")
  print("revenus de source FR")
L = (("Nombre de parts", ("Base: seul 1, couple 2",
  "Veuf avec enfants: 2",
  "Enf. 1 et 2: +1/2, 3e+: +1",
  "Alterne: moitie de ces +",
  "Isole: +1/2 (alterne: +1/4)"), c1),
  ("Rattachement enfant majeur", ("Possible si < 21 ans,",
  "ou < 25 ans s'il etudie,",
  "ou invalide (tout age)"), c2),
  ("Domicile fiscal (4 B)", ("Resident si 1 critere/3 :",
  "foyer/sejour >183 j, activite",
  "pro, centre interets eco."), c3))''',
'''SIT = ("Seul (celib., divorce)",
  "Couple (marie, pacse)",
  "Veuf avec enfants")
def fin(i, rd, cr):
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
 i = num("Impot brut")
 s = cm("Situation", ("Seul", "Couple"))
 d = dec(i, s == 2)
 ok()
 print("Si impot < " + eu((897, 1483)[s - 1] / .4525))
 rs("Decote", eu(d))
 rs("IMPOT APRES DECOTE", eu(i - d))
def c8():
 i = num("Impot avant credits")
 ok()
 if i < 61:
  print("NON mis en recouvrement")
  print("(credits restitues)")
 else:
  print("Mis en recouvrement")
  rs("A payer", eu(ar(i)))
def c9():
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
  "rembourse) ; niches 10 000"), c9))''',
'''def d10(s):
 return min(max(s * .1, 509), 14555, s)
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
 s = num("Salaire net imposable")
 d = d10(s)
 ok()
 rs("10% du salaire", eu(s * .1))
 rs("Deduction retenue", eu(d))
 rs("REVENU NET", eu(s - d))
def c12():
 p = num("Pensions du foyer")
 a = min(p * .1, 4439)
 ok()
 rs("Abattement", eu(a))
 rs("PENSIONS NETTES", eu(p - a))
def c13():
 a = num("Distance aller (km)")
 j = num("Jours travailles", 0, 366)
 ok()
 if a > 40:
  rs("Sans limite", fm(a * 2 * j) + " km")
  print("Aller limite a 40 km")
  a = 40
 rs("DISTANCE ANNUELLE", fm(a * 2 * j) + " km")
def c14():
 v = num("Puissance (CV)", 1, 99)
 d = num("Distance annuelle (km)")
 x, t = km(v, d, yn("Vehicule electrique"))
 ok()
 print(t)
 rs("FRAIS KM", eu(x))
def c15():
 c = num("Cout d'un repas")
 n = num("Nombre de repas")
 u = max(c - 5.45, 0)
 ok()
 rs("Deductible/repas", eu(u))
 rs("FRAIS DE REPAS", eu(u * n))
def c16():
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
  "-> on garde le plus eleve"), c16))''',
'''MI = (("Vente/hebergement BIC", .71, .01, 188700, 203100),
  ("Services BIC", .5, .017, 77700, 83600),
  ("Liberal BNC", .34, .022, 77700, 83600))
P = 48060
def c17():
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
  "Madelin: plafonds non geres"), c18))''',
'''def c19():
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
  "Eco N+1 = CSG deduc. x TMI"), c23))''',
'''def c24():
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
 l = num("Loyers bruts")
 i = num("Interets d'emprunt")
 r = l - i - num("Autres charges")
 if r >= 0:
  ok()
  rs("REVENU FONCIER", eu(r))
  return
 p = 21400 if yn("Renovation energetique") else 10700
 t = tx()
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
  "Charges: +20 EUR par local"), c25))''',
'''def c26():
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
  "Pension <=6 855 x TMI parents"), c28))''',
'''def c29():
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
 x = ent("Collegiens") * 61 + ent("Lyceens") * 153
 x += ent("Etudiants (superieur)") * 183
 ok()
 rs("REDUCTION", eu(x))
def c32():
 b = min(num("Depenses (1 personne)"), 10000)
 ok()
 rs("Base retenue", eu(b))
 rs("REDUCTION 25%", eu(b * .25))
def c33():
 v = num("Versements au capital")
 s = cm("Situation", ("Seul", "Couple"))
 t = (.18, .25)[cm("Taux", ("18%", "25%")) - 1]
 b = min(v, 12000 * s)
 ok()
 rs("Base retenue", eu(b))
 rs("REDUCTION", eu(b * t))
def c34():
 d = num("Depenses (aides deduites)")
 p = min(12000 + 1500 * ent("Enfants + pers. > 65 ans"), 15000)
 ok()
 rs("Plafond", eu(p))
 rs("CREDIT 50%", eu(min(d, p) * .5))
def c35():
 n = ent("Enfants de moins de 6 ans", 1)
 f = num("Frais de garde")
 b = min(max(f - num("Aides percues (CMG...)"), 0), 3500 * n)
 ok()
 rs("Base retenue", eu(b))
 rs("CREDIT 50%", eu(b * .5))
def c36():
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
  ("Cotisations syndicales", ("Credit 66% des cotisations",), c36))''',
)

main()
