"""Tests des échanges entre agents, des votes et des travaux montrés au bureau."""
import json
import re
import sys
import tempfile
import unittest
from argparse import Namespace
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from studio import commun, dossier, equipe, paroles
from studio.commun import ErreurStudio


class Equipe(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.videos = Path(tmp.name, "videos")
        (self.videos / "ep1").mkdir(parents=True)
        p = mock.patch.object(commun, "VIDEOS", self.videos)
        p.start()
        self.addCleanup(p.stop)

    def test_un_message_attend_une_reponse(self):
        equipe.dire("ep1", "Iris", "plume", "correction", "Les mains, l'IA les rate.\nJe propose le combiné · seul.")
        equipe.dire("ep1", "echo", "plume", "question", "Le bip, une fois ou deux ?")
        equipe.dire("ep1", "plume", "tous", "vote", "Je vote A.")
        self.assertEqual([m["de"] for m in equipe.sans_reponse(equipe.lire("ep1"))], ["iris", "echo"])
        equipe.dire("ep1", "Plume", "Iris", "réponse", "Adopté, je réécris la ligne.")
        self.assertEqual([m["de"] for m in equipe.sans_reponse(equipe.lire("ep1"))], ["echo"])
        m = equipe.lire("ep1")[0]
        self.assertEqual((m["a"], m["genre"], m["texte"]), ("plume", "correction", "Les mains, l'IA les rate. Je propose le combiné · seul."))

    def test_messages_refuses(self):
        for args in (("ep1", "iris", "iris", "idee", "x"), ("ep1", "bob", "iris", "idee", "x"), ("ep1", "iris", "plume", "cri", "x"),
                     ("ep1", "iris", "plume", "idee", "  "), ("ep1", "iris", "plume", "idee", "x" * 401), ("ailleurs", "iris", "plume", "idee", "x"),
                     ("../ep1", "iris", "plume", "idee", "x")):
            with self.assertRaises(ErreurStudio, msg=args):
                equipe.dire(*args)
        self.assertFalse((self.videos / "ep1" / "echanges.md").exists())

    def test_chaque_message_part_une_fois(self):
        equipe.dire("ep1", "cut", "vous", "question", "On garde le silence ?")
        envoi = equipe.a_envoyer("ep1")
        self.assertEqual(len(envoi), 1)
        d = json.loads(Path(envoi[0]["file_path"]).read_text(encoding="utf-8"))
        self.assertEqual((d["de"], d["a"], d["genre"], d["episode"]), ("cut", "vous", "question", "ep1"))
        self.assertRegex(d["maj"], r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")
        self.assertEqual(equipe.a_envoyer("ep1")[0]["path"], envoi[0]["path"])  # rien n'est perdu si l'envoi échoue
        self.assertEqual(equipe.Partis().noter("ep1"), 1)
        self.assertEqual(equipe.a_envoyer("ep1"), [])
        equipe.dire("ep1", "carl", "viral", "idee", "Publier à 19 h.")
        self.assertEqual(len(equipe.a_envoyer("ep1")), 1)

    def rapport(self, **change):
        r = {"sujet": "Quelle accroche ?", "votes": {"plume": "A", "iris": "B", "viral": "B"}, "choix": "B",
             "propositions": [{"titre": "La naissance", "auteur": "plume", "texte": "Six mots."}, {"titre": "La règle", "auteur": "viral"}],
             "corrections": [{"de": "iris", "sur": "B", "texte": "Plus court.", "titre": "La règle courte"}],
             "verdict": "La B.", "decisions": [{"texte": "Garder la B", "responsable": "Plume"}, {"texte": "Publier vendredi", "responsable": "carl", "statut": "a_valider"}], **change}
        f = self.videos / "conseil.json"
        f.write_text(json.dumps(r), encoding="utf-8")
        return f

    def test_conseil(self):
        d, envoi, compte = equipe.conseil(self.rapport())
        self.assertRegex(envoi["path"], r"^reunions/\d{8}-\d{6}-conseil$")
        self.assertEqual(json.loads(Path(envoi["file_path"]).read_text(encoding="utf-8")), d)
        self.assertEqual(d["propositions"][1], {"lettre": "B", "titre": "La règle courte", "auteur": "viral", "corrigee": True})
        self.assertEqual([m["qui"] for m in d["messages"]], ["plume", "viral", "iris", "atlas"])
        self.assertEqual([x["statut"] for x in d["decisions"]], ["adoptee", "a_valider"])
        self.assertEqual((d["etat"], d["choix"], d["messages"][-1]["verdict"]), ("terminee", "B", True))
        self.assertIn("B « La règle courte » : 2", compte)

    def test_conseil_refuse(self):
        for change in ({"votes": {"plume": "C"}}, {"votes": {"atlas": "A"}}, {"choix": "Z"}, {"verdict": ""}, {"decisions": []},
                       {"propositions": [{"titre": "Seule", "auteur": "plume"}]}, {"decisions": [{"texte": "x", "responsable": "cut", "statut": "faite"}]},
                       {"choix": "A", "verdict": "La A."}):  # contre la majorité sans dire pourquoi
            with self.assertRaises(ErreurStudio, msg=change):
                equipe.conseil(self.rapport(**change))
        equipe.conseil(self.rapport(choix="A", verdict="La B plaît plus, mais la A pose la question dès la première seconde."))

    def test_travail_de_chaque_agent(self):
        for nom, agent, projet in (("ep1/1-script.md", "plume", "ep1"), ("ep1/7-lancement.md", "carl", "ep1"), ("comptes.md", "carl", ""), ("veille/2026-12-27.md", "vigie", "")):
            f = self.videos / nom
            f.parent.mkdir(exist_ok=True)
            f.write_text("Fait.", encoding="utf-8")
            e = dossier.travail(f, "Titre", "Résumé")
            d = json.loads(Path(e["file_path"]).read_text(encoding="utf-8"))
            self.assertEqual((d["agent"], d["projet"], d["texte"]), (agent, projet, "Fait."), nom)
        (self.videos / "ep1" / "notes.md").write_text("x", encoding="utf-8")
        with self.assertRaises(ErreurStudio):
            dossier.travail(self.videos / "ep1" / "notes.md", "Titre", "Résumé")

    def test_restaurer_ne_renvoie_pas_les_messages(self):
        equipe.dire("ep1", "iris", "plume", "idee", "Le combiné seul.")
        f = self.videos.parent / "copie"
        f.write_text(json.dumps({"id": "textes-1", "version": 1, "data": {"textes": {"echanges.md": (self.videos / "ep1" / "echanges.md").read_text(encoding="utf-8")}}}), encoding="utf-8")
        (self.videos / "ep1" / "echanges.md").unlink()
        dossier.restaurer("ep1", dossier.Copie(f))
        self.assertEqual((len(equipe.lire("ep1")), equipe.a_envoyer("ep1")), (1, []))

    def test_guillemets_francais(self):
        self.assertEqual(paroles.mots_de("Il dit : « Décroche, Lucie. » Non !"),
                         ["Il", "dit\u00a0:", "«\u00a0Décroche,", "Lucie.\u00a0»", "Non\u00a0!"])


class Fiches(unittest.TestCase):
    """Huit agents, les mêmes partout : outil, fiches de Claude Code et page du bureau."""

    def test_memes_agents_partout(self):
        racine = Path(__file__).resolve().parents[3]
        fiches = {p.stem: p.read_text(encoding="utf-8") for p in (racine / "agents").glob("*.md")}
        self.assertEqual(set(fiches), set(equipe.AGENTS))
        entetes = {nom: dict(x.split(": ", 1) for x in texte.split("---\n")[1].splitlines()) for nom, texte in fiches.items()}
        for nom, e in entetes.items():
            self.assertEqual(e["name"], nom)
            self.assertIn("mcp__claude-in-chrome__*", e["tools"], nom)
            self.assertIn("navigateur.md", fiches[nom], nom)
        self.assertEqual(len({e["color"] for e in entetes.values()}), 8)
        page = (racine / "skills/video/bureau/jeu/equipe.js").read_text(encoding="utf-8")
        for nom in equipe.AGENTS:
            self.assertIn(f"{nom}: {{", page)

    def test_les_liens_du_skill_existent(self):
        skill = Path(__file__).resolve().parents[1]
        for page in [skill / "SKILL.md", *(skill / "references").glob("*.md")]:
            for lien in re.findall(r"\]\(([\w./-]+\.md)\)", page.read_text(encoding="utf-8")):
                self.assertTrue((page.parent / lien).is_file(), f"{page.name} : {lien}")


class Noms(unittest.TestCase):
    def test_nom_de_dossier_sans_accent(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("outil", Path(__file__).resolve().parents[1] / "studio.py")
        outil = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(outil)
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(outil, "VIDEOS", Path(tmp)), redirect_stdout(StringIO()):
            outil.nouveau(Namespace(nom="L'œil du Répondeur, épisode 2 !"))
            self.assertEqual([p.name for p in Path(tmp).iterdir()], ["l-oeil-du-repondeur-episode-2"])
            with self.assertRaises(ErreurStudio):
                outil.nouveau(Namespace(nom="…"))


if __name__ == "__main__":
    unittest.main()
