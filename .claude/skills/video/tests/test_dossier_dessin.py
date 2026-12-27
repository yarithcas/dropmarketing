"""Tests de la sauvegarde privée et des plans dessinés."""
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np
from PIL import Image

from studio import commun, dessin, dossier
from studio.commun import ErreurStudio


class Bureau(unittest.TestCase):
    """Un faux bureau : il garde les documents envoyés et les rend comme « db_list » avec as_file."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp, self.docs = Path(tmp.name), {}
        self.machine("a")

    def machine(self, nom):
        """Change de machine : un autre dossier videos/, vide la première fois."""
        self.videos = self.tmp / nom / "videos"
        self.videos.mkdir(parents=True, exist_ok=True)
        p = mock.patch.object(commun, "VIDEOS", self.videos)
        p.start()
        self.addCleanup(p.stop)

    def ecrire(self, chemin, contenu):
        p = self.videos / chemin
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(contenu if isinstance(contenu, bytes) else contenu.encode())

    def copie(self):
        f = self.tmp / "copie.txt"
        f.write_text("".join(json.dumps({"notice": "…", "data": d, "id": n, "version": v}) + "\n" for n, (d, v) in self.docs.items()))
        return dossier.Copie(f)

    def envoyer(self, quoi="ep1", **options):
        r = dossier.preparer(quoi, self.copie(), **options)
        for lot in r["lots"]:
            self.assertLess(sum(os.path.getsize(e["file_path"]) for e in lot), 960 * 1024)
            for e in lot:
                nom = e["path"].rsplit("/", 1)[1]
                self.assertEqual(e.get("ifVersion"), self.docs.get(nom, (None, None))[1])
                self.assertLess(os.path.getsize(e["file_path"]), 256 * 1024)
                self.docs[nom] = (json.loads(Path(e["file_path"]).read_text()), (e.get("ifVersion") or 0) + 1)
        for e in r["perimes"]:
            del self.docs[e["path"].rsplit("/", 1)[1]]
        return r

    def test_aller_retour_vers_une_machine_neuve(self):
        image, voix = os.urandom(5000), os.urandom(700_000)
        self.ecrire("ep1/1-script.md", "L'été, « demain » 🎬\n")
        self.ecrire("ep1/montage.json", "{}")
        self.ecrire("ep1/medias/s1.svg", "<svg/>" + "x" * 150_000)
        self.ecrire("ep1/medias/s1.mp4", b"refait par dessiner")
        self.ecrire("ep1/medias/s2.svg", "<svg/>" + "y" * 150_000)
        self.ecrire("ep1/medias/photo.png", image)
        self.ecrire("ep1/audio/voix.mp3", voix)
        self.ecrire("ep1/rushes/gros.mov", b"jamais envoye")
        r = self.envoyer()
        self.assertEqual([Path(m).name for m in r["medias"]], ["photo.png"])
        r = self.envoyer()
        self.assertEqual((r["lots"], r["medias"], r["perimes"], r["messages"]), ([], [], [], []))

        self.machine("b")
        r = dossier.restaurer("ep1", self.copie())
        self.assertEqual(r["messages"], [])
        self.assertEqual((self.videos / "ep1/1-script.md").read_text(), "L'été, « demain » 🎬\n")
        self.assertEqual((self.videos / "ep1/audio/voix.mp3").read_bytes(), voix)
        self.assertEqual(list(r["medias"]), ["medias/photo.png"])
        self.assertFalse((self.videos / "ep1/medias/s1.mp4").exists())
        rapporte = self.tmp / "blob-123.png"
        rapporte.write_bytes(image)
        self.assertEqual(dossier.ranger_medias("ep1", self.copie(), [rapporte]), ["medias/photo.png"])
        self.assertEqual(self.envoyer()["lots"], [])

    def test_une_version_inconnue_n_est_jamais_ecrasee(self):
        self.ecrire("memo.md", "un")
        self.envoyer("equipe")
        self.machine("b")
        dossier.restaurer("equipe", self.copie())
        self.ecrire("memo.md", "deux, écrit sur b")
        self.envoyer("equipe")
        self.machine("a")
        self.ecrire("memo.md", "trois, écrit sur a sans avoir vu b")
        r = self.envoyer("equipe")
        self.assertIn("autre version", " ".join(r["messages"]))
        self.assertEqual(self.copie().textes["memo.md"], "deux, écrit sur b")
        r = dossier.restaurer("equipe", self.copie())
        self.assertIn("deux versions", " ".join(r["messages"]))
        self.assertEqual((self.videos / "memo.md").read_text(), "trois, écrit sur a sans avoir vu b")
        self.assertEqual((self.videos / "memo.md.bureau").read_text(), "deux, écrit sur b")

    def test_un_fichier_en_retard_se_met_a_jour_seul(self):
        self.ecrire("memo.md", "un")
        self.envoyer("equipe")
        self.machine("b")
        dossier.restaurer("equipe", self.copie())
        self.ecrire("memo.md", "deux")
        self.envoyer("equipe")
        self.machine("a")
        dossier.restaurer("equipe", self.copie())
        self.assertEqual((self.videos / "memo.md").read_text(), "deux")

    def test_suppression_voulue_ou_fichier_jamais_rapporte(self):
        self.ecrire("ep1/1-script.md", "a")
        self.ecrire("ep1/medias/s1.svg", "<svg/>")
        self.envoyer()
        self.machine("b")
        self.ecrire("ep1/2-plans.md", "b")
        self.assertIn("gardé au bureau", " ".join(self.envoyer()["messages"]))
        self.assertEqual(set(self.copie().textes), {"1-script.md", "2-plans.md", "medias/s1.svg"})
        self.machine("a")
        (self.videos / "ep1/medias/s1.svg").unlink()
        self.envoyer()
        self.assertEqual(set(self.copie().textes), {"1-script.md", "2-plans.md"})

    def test_chemins_dangereux_refuses(self):
        for chemin in ("../../CLAUDE.md", "/etc/x.md", ".synchro.json", "medias/../../x.md", "x.sh"):
            self.docs = {"textes-1": ({"textes": {chemin: "x"}}, 1)}
            with self.assertRaises(ErreurStudio, msg=chemin):
                dossier.restaurer("ep1", self.copie())

    def test_dossier_d_equipe_neuf(self):
        dossier.restaurer("equipe", dossier.Copie(None))
        self.assertIn("Mémo", (self.videos / "memo.md").read_text())
        self.assertTrue((self.videos / "statistiques.csv").read_text().startswith("date,episode"))


@unittest.skipUnless(shutil.which("node"), "Node absent")
class Dessins(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)

    def test_clip_anime_avec_fichier_commun(self):
        (self.d / "_commun.svg").write_text('<defs><symbol id="carre"><rect width="1080" height="1920" fill="#fff"/></symbol></defs>')
        (self.d / "s1.svg").write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 1920" data-duree="2"><!-- inclure _commun.svg -->'
            '<style>#c{animation:montrer 1s 1s steps(1) both}@keyframes montrer{from{opacity:0}to{opacity:1}}</style>'
            '<rect width="1080" height="1920" fill="#000"/><g id="c"><use href="#carre"/></g></svg>')
        self.assertEqual([p.name for p in dessin.sources(self.d)], ["s1.svg"])
        plan = dessin.Plan(self.d / "s1.svg")
        self.assertFalse(plan.a_jour)
        dessin.dessiner([plan], format="1:1")
        self.assertTrue(plan.a_jour)
        self.assertAlmostEqual(commun.sonder(plan.sortie)["video"]["duree"], 2, delta=0.05)
        clartes = []
        for t in (0.5, 1.5, 1.95):  # noir pendant une seconde, noir jusqu'à la fin du pas, puis l'état final
            brut = commun.executer(["ffmpeg", "-v", "error", "-ss", t, "-i", plan.sortie, "-frames:v", 1, "-f", "rawvideo", "-pix_fmt", "gray", "-"]).stdout
            clartes.append(np.frombuffer(brut, np.uint8).mean())
        self.assertLess(max(clartes), 5)
        self.assertEqual(sorted(p.name for p in self.d.glob(".*")), [], "la page temporaire reste")
        (self.d / "_commun.svg").write_text("<defs/>")
        os.utime(self.d / "_commun.svg", (plan.date + 60, plan.date + 60))
        self.assertFalse(dessin.Plan(self.d / "s1.svg").a_jour, "un changement du fichier commun doit redessiner")

    def test_l_animation_est_photographiee_au_bon_instant(self):
        (self.d / "s1.svg").write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 1080" data-duree="1">'
            '<style>rect{animation:clarte 1s linear both}@keyframes clarte{from{fill:#000}to{fill:#fff}}</style>'
            '<rect width="1080" height="1080"/></svg>')
        vues = dessin.dessiner([dessin.Plan(self.d / "s1.svg")], format="1:1", brouillon=True)
        self.assertEqual([round(np.asarray(v).mean() / 255, 1) for _, v in vues], [0.0, 0.5, 1.0])
        self.assertFalse((self.d / "s1.mp4").exists())

    def test_image_fixe_et_erreurs(self):
        (self.d / "s1.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><rect width="10" height="10" fill="red"/></svg>')
        plan = dessin.Plan(self.d / "s1.svg")
        dessin.dessiner([plan], format="1:1")
        with Image.open(plan.sortie) as image:
            self.assertEqual((plan.sortie.name, image.size), ("s1.png", (1620, 1620)))
        (self.d / "s2.svg").write_text("<svg><!-- inclure absent.svg --></svg>")
        with self.assertRaisesRegex(ErreurStudio, "absent.svg"):
            dessin.Plan(self.d / "s2.svg")
        (self.d / "s3.svg").write_text('<svg><image href="photo-absente.png" width="10" height="10"/></svg>')
        with self.assertRaisesRegex(ErreurStudio, "photo-absente.png"):
            dessin.dessiner([dessin.Plan(self.d / "s3.svg")], brouillon=True)


if __name__ == "__main__":
    unittest.main()
