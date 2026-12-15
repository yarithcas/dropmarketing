# Categorie 1 : foyer fiscal et parts (F1 a F3)
# Code charge par volvic.py (fonctions de base.py).

def c1():
    # F1 nombre de parts (diapo 18)
    s = cm("Situation", ("Celibataire/divorce",
                         "Marie/pacse", "Veuf"))
    e = ent("Enfants a charge exclusive")
    a = ent("Enfants en alternance")
    i = s == 1 and e + a > 0 and yn("Parent isole")
    b = 2 if s == 2 or (s == 3 and e + a) else 1
    k = 0
    for j in range(e + a):
        # 1er et 2e : 1/2 ; 3e et + : 1
        # alternance : moitie (comptes apres)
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
    # F2 rattachement d'un enfant majeur (diapo 17)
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
    # F3 domicile fiscal, art. 4 B (diapo 9)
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
      "pro, centre interets eco."), c3))
