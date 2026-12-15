# Tests de l'application volvic.py (executes sous CPython).
# Lancer : python3 volvic/tests/test_volvic.py
# Chaque scenario simule les touches tapees sur la NumWorks et
# verifie le resultat affiche (valeurs issues des corriges du PPT).
import os
import sys

ICI = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ICI, "..", "volvic.py")
LARGEUR = 29          # caracteres visibles par ligne (30 tient tout juste)


class Console:
    """Simule la console NumWorks : input() scripte + capture de print()."""

    def __init__(self):
        self.lignes = []
        self.entrees = []

    def print(self, *a, **k):
        s = " ".join(str(x) for x in a)
        for l in s.split("\n"):
            self.lignes.append(l)

    def input(self, invite=""):
        if not self.entrees:
            v = ""
        else:
            v = self.entrees.pop(0)
        self.lignes.append(invite + v)
        self.invites.append(invite)
        return v


def charger():
    c = Console()
    c.invites = []
    ns = {"print": c.print, "input": c.input, "__name__": "volvic"}
    code = open(SRC, encoding="utf-8").read()
    exec(compile(code, "volvic.py", "exec"), ns)   # main() sort tout de suite
    return ns, c


NS, CON = charger()


def calc(n):
    """Retourne le calculateur numero n (1..36) : charge sa categorie
    comme le fait le menu de la calculatrice (charge(k) -> L)."""
    cats = NS["CATS"]
    for k in range(len(cats) - 1, -1, -1):
        if n >= cats[k][1]:
            return NS["charge"](k)[n - cats[k][1]]
    raise KeyError(n)


def lancer(n, saisies):
    CON.lignes = []
    CON.invites = []
    CON.entrees = [str(s) for s in saisies] + [""]   # "" = EXE -> menu
    NS["run"](calc(n), n)
    reste = list(CON.entrees)
    return list(CON.lignes), reste


ERREURS = []
NB = [0]


def verifie(nom, n, saisies, attendus, absents=()):
    NB[0] += 1
    lignes, reste = lancer(n, saisies)
    texte = "\n".join(lignes)
    # un resultat trop long s'affiche sur 2 lignes : "libelle" puis "  = valeur"
    texte_n = texte.replace("\n  = ", " = ")
    pb = []
    if reste:
        pb.append("saisies non consommees : %r" % reste)
    for a in attendus:
        if a not in texte_n:
            pb.append("attendu absent : %r" % a)
    for a in absents:
        if a in texte:
            pb.append("texte inattendu : %r" % a)
    for l in lignes:
        if len(l) > LARGEUR and not any(l.startswith(i) for i in CON.invites if i):
            pb.append("ligne trop longue (%d) : %r" % (len(l), l))
    for i in CON.invites:
        if len(i) > 22:
            pb.append("invite trop longue (%d) : %r" % (len(i), i))
    if pb:
        ERREURS.append((nom, pb, texte))
        print("ECHEC  F%-2d %s" % (n, nom))
    else:
        print("ok     F%-2d %s" % (n, nom))
    return texte


# ------------------------------------------------------------------
# Moteur : bareme, plafonnement, decote (valeurs calculees a la main)
# ------------------------------------------------------------------
def egal(a, b, tol=0.005):
    return abs(a - b) <= tol


def test_moteur():
    ir1, brut, dec, tm = NS["ir1"], NS["brut"], NS["dec"], NS["tm"]
    assert egal(ir1(11600), 0)
    assert egal(ir1(29579), (29579 - 11600) * .11)
    assert egal(ir1(30000), 2103.99)
    assert egal(ir1(45000), 6603.99)
    assert tm(11600) == 0 and tm(11601) == .11 and tm(29579) == .11
    assert tm(29580) == .3 and tm(84578) == .41 and tm(181918) == .45
    # Diapo 22 : 90 000 EUR, maries 2 enfants (3 parts) -> QF 30 000, TMI 30 %
    assert tm(90000 / 3) == .3
    i, f = brut(90000, 3, 2)
    assert f == 1 and egal(i, 13207.98 - 3614)          # 9 593,98
    i, f = brut(30000, 1, 1)
    assert f == 0 and egal(i, ir1(30000))
    assert egal(dec(1000, False), 897 - 452.5)
    assert egal(dec(3000, True), 1483 - .4525 * 3000) and dec(3000, False) == 0
    assert egal(dec(100, False), 100)                    # decote <= impot
    assert NS["fm"](1234567.891) == "1 234 567,89"
    assert NS["fm"](3400) == "3 400" and NS["fm"](-4731) == "-4 731"
    assert NS["fm"](2.75, 1) == "2,75" and NS["fm"](2.5, 1) == "2,5"
    assert NS["fm"](-0.001) == "0" and NS["pc"](.314) == "31,4%"
    assert NS["ar"](9593.5) == 9594 and NS["ar"](-4730.5) == -4731
    print("ok     moteur (bareme, plafonnement, decote, formats)")


def test_calculateurs():
    # ---- 1 Foyer et parts (diapo 18, corrige 2) ----
    verifie("Ines celibataire", 1, [1, 0, 0], ["NOMBRE DE PARTS = 1"])
    verifie("Marc et Lea pacses 2 enf.", 1, [2, 2, 0], ["NOMBRE DE PARTS = 3"])
    verifie("Julien et Sarah 3 enf.", 1, [2, 3, 0], ["NOMBRE DE PARTS = 4"])
    verifie("Hugo et Clara 1 + 1 alterne", 1, [2, 1, 1], ["NOMBRE DE PARTS = 2,75"])
    verifie("Parent isole 1 enfant", 1, [1, 1, 0, 1], ["NOMBRE DE PARTS = 2"])
    verifie("Parent isole 3 enfants", 1, [1, 3, 0, 1], ["NOMBRE DE PARTS = 3,5"])
    verifie("Celibataire 2 enf. non isole", 1, [1, 2, 0, 0], ["NOMBRE DE PARTS = 2"])
    verifie("Veuf 1 enfant", 1, [3, 1, 0], ["NOMBRE DE PARTS = 2,5"])
    verifie("Veuf sans enfant", 1, [3, 0, 0], ["NOMBRE DE PARTS = 1"])
    verifie("Isole, enfants alternes", 1, [1, 0, 2, 1], ["Parent isole = +0,25",
                                                       "NOMBRE DE PARTS = 1,75"])
    verifie("Enfant 20 ans", 2, [20], ["POSSIBLE", "moins de 21 ans"])
    verifie("Etudiant 23 ans", 2, [23, 1], ["POSSIBLE", "etudiant"])
    verifie("27 ans invalide", 2, [27, 1], ["POSSIBLE", "invalide"])
    verifie("24 ans non etudiant", 2, [24, 0, 0], ["IMPOSSIBLE"])
    verifie("Paul (80% revenus FR)", 3, [0, 0, 1], ["RESIDENT"])
    verifie("Non-resident", 3, [0, 0, 0], ["NON-RESIDENT"])

    # ---- 2 Calcul de l'IR ----
    verifie("Bareme diapo 22", 4, [90000, 3],
            ["QF = 30 000 EUR", "TMI = 30%", "x 3 parts = 6 311,97 EUR"])
    verifie("IR complet 90 000 couple 3 parts", 5, [90000, 0, 2, 3, 0, 0],
            ["2 RNI = 90 000 EUR", "TMI = 30%", "4 Impot brut = 9 593,98 EUR",
             "(plafonnement QF)", "5 Decote = 0 EUR", "IMPOT A PAYER = 9 594 EUR"])
    verifie("IR complet celibataire 30 000", 5, [30000, 0, 1, 1, 0, 0],
            ["4 Impot brut = 2 103,99 EUR", "IMPOT A PAYER = 2 104 EUR"],
            absents=["plafonnement"])
    verifie("IR complet avec decote", 5, [20000, 0, 1, 1, 0, 0],
            # 8 400 x 11 % = 924 ; decote 897 - 418,11 = 478,89 ; 445,11
            ["4 Impot brut = 924 EUR", "5 Decote = 478,89 EUR",
             "IMPOT A PAYER = 445 EUR"])
    verifie("IR complet avec saisie d'une somme", 5, ["30000+5000", "2000", 1, 1, 0, 0],
            ["1 RBG = 35 000 EUR", "2 RNI = 33 000 EUR"])
    verifie("Plafonnement QF", 6, [90000, 2, 3],
            ["Avantage QF = 6 896,01 EUR", "Plafond = 3 614 EUR",
             "Avantage plafonne", "IMPOT BRUT = 9 593,98 EUR"])
    verifie("Plafonnement non atteint", 6, [30000, 2, 2.5],
            ["IMPOT BRUT = "], absents=["plafonne !"])
    verifie("Decote seul 1 000", 7, [1000, 1],
            ["Decote = 444,50 EUR", "IMPOT APRES DECOTE = 555,50 EUR",
             "Si impot < 1 982,32 EUR"])
    verifie("Decote couple 3 000", 7, [3000, 2],
            ["Decote = 125,50 EUR", "IMPOT APRES DECOTE = 2 874,50 EUR"])
    verifie("Seuil 61 EUR", 8, [55], ["NON mis en recouvrement"])
    verifie("Seuil 61 EUR depasse", 8, [61], ["Mis en recouvrement", "A payer = 61 EUR"])
    verifie("Exercice 12 (famille Petit)", 9, [2900, 1131, 6500, 6500],
            ["Apres reductions = 1 769 EUR", "REMBOURSEMENT = 4 731 EUR"],
            absents=["Niches > 10 000"])
    verifie("Reductions perdues", 9, [500, 800, 0, 0],
            ["Reduc. perdues = 300 EUR", "IMPOT A PAYER = 0 EUR"])
    verifie("Niches depassees", 9, [20000, 0, 12000, 12000],
            ["Excedent perdu = 2 000 EUR"])

    # ---- 3 Salaires et frais (corriges 4 et 5) ----
    verifie("Lucas apprenti 23 000", 10, [1, 23000],
            ["Imposable = 1 378 EUR", "Net apres 10% = 869 EUR"])
    verifie("Emma job etudiant 22 ans", 10, [3, 6200, 22],
            ["Imposable = 795 EUR", "Net apres 10% = 286 EUR"])
    verifie("Leo 27 ans", 10, [3, 4000, 27],
            ["pas d'exo", "Imposable = 4 000 EUR", "Net apres 10% = 3 491 EUR"])
    verifie("Ines stage 4 800", 10, [2, 4800], ["Imposable = 0 EUR", "Net apres 10% = 0 EUR"])
    verifie("Heures sup 9 000", 10, [4, 9000], ["Exonere = 7 500 EUR", "Imposable = 1 500 EUR"],
            absents=["Net apres"])
    verifie("Sophie 10% de 34 000", 11, [34000], ["Deduction retenue = 3 400 EUR",
                                                  "REVENU NET = 30 600 EUR"])
    verifie("Minimum 509", 11, [3000], ["Deduction retenue = 509 EUR"])
    verifie("Maximum 14 555", 11, [200000], ["Deduction retenue = 14 555 EUR"])
    verifie("Pensions 30 000", 12, [30000], ["Abattement = 3 000 EUR"])
    verifie("Pensions plafond foyer", 12, [60000], ["Abattement = 4 439 EUR"])
    verifie("Sophie distance", 13, [28, 215], ["DISTANCE ANNUELLE = 12 040 km"])
    verifie("Distance > 40 km", 13, [50, 200], ["Aller limite a 40 km",
                                                "DISTANCE ANNUELLE = 16 000 km"])
    verifie("Sophie 5 CV 12 040 km", 14, [5, 12040, 0],
            ["d x 0,357 + 1 395", "FRAIS KM = 5 693,28 EUR"])
    verifie("3 CV 4 000 km", 14, [3, 4000, 0], ["FRAIS KM = 2 116 EUR"])
    verifie("7 CV 25 000 km electrique", 14, [9, 25000, 1],
            ["(+20%)", "FRAIS KM = 14 100 EUR"])
    verifie("Repas 12 EUR x 200", 15, [12, 200], ["Deductible/repas = 6,55 EUR",
                                                 "FRAIS DE REPAS = 1 310 EUR"])
    verifie("Exercice 5 Sophie", 16, [34000, 28, 215, 5, 0, 0],
            ["Frais km = 5 693,28 EUR", "Deduction 10% = 3 400 EUR",
             "-> FRAIS REELS", "Gain = 2 293,28 EUR", "Revenu imposable = 28 306,72 EUR"])
    verifie("10% meilleur", 16, [34000, 0, 0, 500],
            ["-> DEDUCTION 10%", "Revenu imposable = 30 600 EUR"])

    # ---- 4 TNS et Madelin ----
    verifie("Micro services 50 000", 17, [2, 50000, 0, 30],
            ["Abattement 50% = 25 000 EUR", "BENEFICE MICRO = 25 000 EUR",
             "Seuil 2025 77 700 OK", "Versement lib. 1,7% = 850 EUR", "-> VL"])
    verifie("Micro vente depassement", 17, [1, 195000, 0, 11],
            ["Seuil 2025 188 700 DEPASSE", "Seuil 26-28 203 100 OK"])
    verifie("Micro BNC charges reelles", 17, [3, 40000, 20000, 30],
            ["BENEFICE MICRO = 26 400 EUR", "Benefice reel = 20 000 EUR", "-> REEL"])
    verifie("Micro abattement minimum 305", 17, [3, 500, 0, 0],
            ["Abattement 34% = 305 EUR"])
    verifie("Madelin/PER TNS 60 000", 18, [60000, 5000, 2000, 30],
            ["Plafond PER TNS = 7 791 EUR", "PER deductible = 5 000 EUR",
             "BENEFICE IMPOSABLE = 53 000 EUR", "Economie IR = 2 100 EUR",
             "Cout reel = 4 900 EUR"])
    verifie("PER TNS plancher", 18, [0, 0, 0, 0], ["Plafond PER TNS = 4 806 EUR"])
    verifie("PER TNS plafond", 18, [1000000, 100000, 0, 45],
            ["Plafond PER TNS = 88 911 EUR"])

    # ---- 5 Placements ----
    verifie("PFU 1 000 2026", 19, [1000, 1], ["IR 12,8% = 128 EUR", "PS 18,6% = 186 EUR",
                                              "PFU 31,4% = 314 EUR", "NET PERCU = 686 EUR"])
    verifie("PFU 1 000 assurance-vie", 19, [1000, 2], ["PFU 30% = 300 EUR"])
    verifie("Interets TMI 11%", 20, [1000, 11], ["PFU 31,4% = 314 EUR",
                                                 "Total bareme = 288,52 EUR", "-> BAREME"])
    verifie("Interets TMI 30%", 20, [1000, 30], ["Total bareme = 465,60 EUR", "-> PFU"])
    verifie("Dividendes TMI 30%", 21, [1000, 30], ["Base IR (60%) = 600 EUR",
                                                   "IR bareme = 180 EUR",
                                                   "Total bareme = 345,60 EUR", "-> PFU"])
    verifie("Dividendes TMI 11%", 21, [1000, 11], ["Total bareme = 244,52 EUR", "-> BAREME"])
    verifie("Dividendes TMI 0%", 21, [1000, 0], ["Total bareme = 186 EUR", "-> BAREME"])
    verifie("TMI saisie 0,3", 21, [1000, "0,3"], ["IR bareme = 180 EUR"])
    verifie("Plus-value 10 000", 22, [15000, 5000, 0, 30, 0],
            ["PLUS-VALUE = 10 000 EUR", "PFU 31,4% = 3 140 EUR",
             "Total bareme = 4 860 EUR", "-> PFU"])
    verifie("PV titres 2015 (10 ans)", 22, [15000, 5000, 0, 11, 1, 10],
            ["Abattement 65% = 6 500 EUR", "IR bareme = 385 EUR",
             "Total bareme = 2 245 EUR", "-> BAREME"])
    verifie("PV titres 5 ans", 22, [15000, 5000, 0, 30, 1, 5], ["Abattement 50% = 5 000 EUR"])
    verifie("Moins-value", 22, [4000, 5000, 0], ["MOINS-VALUE = 1 000 EUR", "Reportable 10 ans"])
    verifie("CSG deductible", 23, [10000, 30], ["CSG deductible = 680 EUR",
                                                "Economie IR N+1 = 204 EUR"])

    # ---- 6 Foncier ----
    verifie("Micro-foncier 12 000", 24, [12000, 2000, 30],
            ["Micro : base 70% = 8 400 EUR", "Reel : base = 10 000 EUR", "-> MICRO"])
    verifie("Reel interessant", 24, [12000, 6000, 30],
            ["Charges/loyers = 50%", "Reel : base = 6 000 EUR", "-> REEL"])
    verifie("Loyers > 15 000", 24, [20000, 3000, 30], ["Micro impossible"])
    verifie("Deficit 12 000", 25, [10000, 4000, 18000, 0, 30],
            ["Deficit foncier = 12 000 EUR", "Impute rev. global = 10 700 EUR",
             "Report 10 ans = 1 300 EUR", "Economie IR = 3 210 EUR"])
    verifie("Deficit d'interets", 25, [3000, 5000, 8000, 0, 30],
            ["Impute rev. global = 8 000 EUR", "Report 10 ans = 2 000 EUR"])
    verifie("Renovation energetique", 25, [10000, 0, 40000, 1, 30],
            ["Impute rev. global = 21 400 EUR", "Report 10 ans = 8 600 EUR"])
    verifie("Benefice foncier", 25, [10000, 2000, 3000], ["REVENU FONCIER = 5 000 EUR"])

    # ---- 7 Charges deductibles ----
    verifie("Pension enfant majeur 30%", 26, [1, 0, 8000, 30],
            ["DEDUCTION = 6 855 EUR", "Economie IR = 2 056,50 EUR"])
    verifie("Enfant heberge", 26, [1, 1, 0, 30], ["DEDUCTION = 4 075 EUR"])
    verifie("Ex-conjoint 12 000", 26, [2, 12000, 30],
            ["DEDUCTION = 12 000 EUR", "Imposable chez l'ex-conjoint"])
    verifie("PER 1 000 a 30%", 27, [1, 40000, 1000, 30],
            ["Plafond = 4 637 EUR", "Economie IR = 300 EUR", "COUT REEL = 700 EUR"])
    verifie("PER plafond 10%", 27, [2, 100000, 15000, 41],
            ["Plafond = 10 000 EUR", "Deductible = 10 000 EUR", "Economie IR = 4 100 EUR"])
    verifie("PER plafond max", 27, [1, 1000000, 50000, 45], ["Plafond = 37 094 EUR"])
    verifie("Rattachement vs pension (TMI 30%)", 28, [80000, 2, 2, 1, 1, 0, 6855],
            ["Impot rattachement = 8 217,98 EUR", "Impot pension = 8 151,48 EUR",
             "-> PENSION", "Gain = 66,50 EUR"])
    verifie("Rattachement vs pension (TMI 11%)", 28, [45000, 2, 2, 1, 1, 0, 3000],
            ["Impot rattachement = 890,40 EUR", "Impot pension = 1 520,77 EUR",
             "-> RATTACHEMENT", "Gain = 630,37 EUR"])

    # ---- 8 Reductions et credits ----
    verifie("1 000 EUR a 30%", 29, [1000, 30, 5000],
            ["Deduction = 300 EUR", "Reduction = 1 000 EUR", "Credit = 1 000 EUR"])
    verifie("Non imposable", 29, [1000, 0, 0],
            ["Reduction = 0 EUR", "perdu = 1 000 EUR", "dont rembourse = 1 000 EUR"])
    verifie("Dons famille Petit", 30, [50000, 600, 0, 800],
            ["Reduction 75% = 450 EUR", "Reduction 66% = 528 EUR",
             "TOTAL REDUCTION = 978 EUR"])
    verifie("Dons Coluche > 1 000", 30, [50000, 1500, 0, 0],
            ["Reduction 75% = 750 EUR", "Reduction 66% = 330 EUR"])
    verifie("Dons apres 14/10/2025", 30, [50000, 1500, 1, 0], ["Reduction 75% = 1 125 EUR"])
    verifie("Dons limite 20%", 30, [10000, 0, 3000],
            ["Reduction 66% = 1 320 EUR", "Hors limite 20% = 1 000 EUR"])
    verifie("Scolarite Nathan lyceen", 31, [0, 1, 0], ["REDUCTION = 153 EUR"])
    verifie("Scolarite 1/1/1", 31, [1, 1, 1], ["REDUCTION = 397 EUR"])
    verifie("EHPAD 12 000", 32, [12000], ["Base retenue = 10 000 EUR", "REDUCTION 25% = 2 500 EUR"])
    verifie("PME couple 25%", 33, [30000, 2, 2], ["Base retenue = 24 000 EUR",
                                                  "REDUCTION = 6 000 EUR"])
    verifie("PME seul 18%", 33, [10000, 1, 1], ["REDUCTION = 1 800 EUR"])
    verifie("Femme de menage Petit", 34, [9500, 2], ["Plafond = 15 000 EUR",
                                                     "CREDIT 50% = 4 750 EUR"])
    verifie("Emploi domicile sans enfant", 34, [20000, 0], ["CREDIT 50% = 6 000 EUR"])
    verifie("Creche Lou", 35, [1, 4200, 0], ["Base retenue = 3 500 EUR",
                                             "CREDIT 50% = 1 750 EUR"])
    verifie("Garde avec aides", 35, [1, 4200, 1500], ["CREDIT 50% = 1 350 EUR"])
    verifie("Cotisations syndicales", 36, [200], ["CREDIT 66% = 132 EUR"])

    # ---- Saisies : retour, erreurs, refaire ----
    lignes, reste = lancer(4, [""])
    assert reste == [""] and lignes[-2:] == ["Revenu net imposable", "? "], \
        "EXE vide doit revenir au menu sans poser d'autre question"
    lignes, reste = lancer(11, ["abc", "-5", "34000"])
    assert sum("Valeur invalide" in l for l in lignes) == 2
    CON.entrees = ["34000", "1", "3000", ""]
    CON.lignes = []
    NS["run"](calc(11), 11)
    t = "\n".join(CON.lignes)
    assert "REVENU NET = 30 600 EUR" in t and "Deduction retenue = 509 EUR" in t
    print("ok     saisies (retour, erreurs, refaire)")


def test_menus():
    # toutes les lignes de menus et d'en-tetes tiennent sur l'ecran
    cats = NS["CATS"]
    total = 0
    for i, cat in enumerate(cats):
        assert len(str(i + 1) + " " + cat[0]) <= LARGEUR, cat[0]
        L = NS["charge"](i)          # compile le code de la categorie
        fin = cats[i + 1][1] if i + 1 < len(cats) else 37
        assert len(L) == fin - cat[1], (cat[0], len(L))
        for it in L:
            assert len("9 " + it[0]) <= LARGEUR, it[0]
            for f in it[1]:
                assert len(f) <= LARGEUR, f
        total += len(L)
    assert total == 36, total
    for k in range(1, 37):
        t = calc(k)[0]
        assert len("F%d %s" % (k, t)) <= LARGEUR, t
    # navigation complete : menu 2, calcul 4, retour, retour, quitter
    CON.entrees = ["2", "1", "90000", "3", "", "", ""]
    CON.lignes = []
    NS["main"]()
    t = "\n".join(CON.lignes)
    assert "TMI = 30%" in t and "Au revoir" in t and not CON.entrees
    print("ok     menus (36 calculateurs, largeur, navigation)")


def test_build():
    # volvic.py (fichier installe) = assemblage exact des sources src/
    sys.path.insert(0, os.path.join(ICI, "..", "outils"))
    import build
    assert build.assembler() == open(SRC, encoding="utf-8").read(), \
        "volvic.py pas a jour : lancer python3 outils/build.py"
    # l'ecran de la NumWorks n'affiche pas les accents : tout en ASCII
    assert all(ord(c) < 128 for c in open(SRC, encoding="utf-8").read()), \
        "caractere non ASCII dans volvic.py"
    print("ok     volvic.py a jour avec src/, tout en ASCII")


if __name__ == "__main__":
    test_build()
    test_moteur()
    test_menus()
    test_calculateurs()
    print()
    print("%d scenarios, %d echec(s)" % (NB[0], len(ERREURS)))
    for nom, pb, texte in ERREURS:
        print("\n### " + nom)
        for p in pb:
            print("  - " + p)
        print("  sortie :\n    " + texte.replace("\n", "\n    "))
    sys.exit(1 if ERREURS else 0)
