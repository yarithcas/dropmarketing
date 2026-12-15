#!/bin/sh
# Telecharge le simulateur officiel NumWorks (meme firmware Epsilon que la
# calculatrice) et l'adapte pour que run.js puisse le piloter.
# A lancer une seule fois. Prerequis : python3, curl, node + playwright.
set -e
cd "$(dirname "$0")"
curl -fsSL -o sim.zip https://my.numworks.com/web_simulators/calculator-graphing.zip
python3 - <<'PY'
import zipfile
z = zipfile.ZipFile("sim.zip")
nom = [n for n in z.namelist() if n.endswith(".html")][0]
html = z.read(nom)
cle = b"let r=await g.create({"
assert html.count(cle) == 1, "version du simulateur non prevue : adapter prepare.sh"
open("sim.html", "wb").write(html.replace(cle, b"let r=window.SIM=await g.create({"))
print("sim.html pret (" + nom + ")")
PY
