#!/bin/sh
# Rejoue les 99 scenarios et mesure la memoire SUR le firmware NumWorks
# (simulateur officiel pilote par run.js) ; une capture d'ecran par test.
# Prerequis : ./prepare.sh lance une fois.
set -e
cd "$(dirname "$0")"
python3 ../../outils/build.py --check
python3 autotest.py sortie
cd sortie
for s in vt1 vt2 vt3 vt4 vt5 vt6 vt7 vt8 vmem; do
  printf '{"scripts":[{"name":"%s.py","file":"%s.py"}],"out":"captures","steps":[{"t":"wait","ms":15000},{"t":"shot","n":"%s"}]}' $s $s $s > $s.json
  node ../run.js $s.json
done
echo "Chaque capture vtK doit afficher 'Scenarios OK : n/n' puis 'FIN TEST K' ;"
echo "vmem affiche la memoire libre au menu et dans chaque categorie."
