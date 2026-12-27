"""Tests du studio : python3 -m unittest discover -s .claude/skills/video/tests"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
RACINE_SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE_SKILL))

import numpy as np
from PIL import Image

from studio import analyse, audio, commun, controle, paroles, sons
from studio.commun import ErreurStudio
from studio.paroles import MotDit
from studio.rendu import Montage, encoder

PHRASE = "Il a reçu une photo de lui, prise demain. Le problème ? Sur la photo, il pleure."


def ffmpeg(*a):
    subprocess.run(["ffmpeg", "-y", "-v", "error", *map(str, a)], check=True)


class Atelier(unittest.TestCase):
    """Un épisode jetable avec une image, une vidéo et une voix factice."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.dossier = Path(cls.tmp.name, "videos", "ep")
        for d in ("medias", "audio", "rendus"):
            (cls.dossier / d).mkdir(parents=True)
        Image.new("RGB", (1200, 2100), (200, 60, 40)).save(cls.dossier / "medias/uni.png")
        x = np.tile(np.linspace(0, 255, 1200, dtype=np.uint8), (2100, 1))
        Image.fromarray(np.dstack([x, x, x])).save(cls.dossier / "medias/rampe.png")
        # Vidéo dont la luminosité monte régulièrement : on sait quelle image on regarde.
        ffmpeg("-f", "lavfi", "-i", "color=gray:s=270x480:r=30:d=3,format=gray,geq=lum='16+2*N'", "-pix_fmt", "yuv420p",
               "-c:v", "libx264", "-crf", 4, cls.dossier / "medias/compteur.mp4")
        # « Voix » : bruit pendant trois phrases, séparées par du silence.
        rng, voix = np.random.default_rng(0), np.zeros((int(6 * 48000), 2), np.float32)
        for a, b in ((0.3, 2.3), (2.9, 3.7), (4.0, 5.4)):
            i, j = int(a * 48000), int(b * 48000)
            voix[i:j] = sons.filtrer(rng.standard_normal(j - i), 200, 3000)[:, None] * 0.15
        cls.voix = cls.dossier / "audio/voix.wav"
        audio.ecrire_wav(voix, cls.voix)
        mots = paroles.repartir("Il a reçu une photo de lui, prise demain.", 0.3, 2.3)
        mots += paroles.repartir("Le problème ?", 2.9, 3.7) + paroles.repartir("Sur la photo, il pleure.", 4.0, 5.4)
        paroles.ecrire_mots(cls.voix, mots)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def montage(self, d, **options):
        d = {"format": "9:16", **d}
        (self.dossier / "montage.json").write_text(json.dumps(d), encoding="utf-8")
        m = Montage(self.dossier, options.pop("variante", None), options.pop("format", None), options.pop("echelle", 0.25))
        self.addCleanup(m.fermer)
        return m

    def messages(self, m, grave=True):
        return " | ".join(c.message for c in controle.verifier_montage(m) if c.grave == grave)


class Lecture(Atelier):
    def test_faute_de_frappe_signalee(self):
        with self.assertRaisesRegex(ErreurStudio, "mouvement"):
            self.montage({"scenes": [{"source": "medias/uni.png", "mouvment": "fixe"}]})
        with self.assertRaisesRegex(ErreurStudio, "zoom-avant"):
            self.montage({"scenes": [{"source": "medias/uni.png", "mouvement": "zoom-avan"}]})

    def test_fichier_absent_et_scene_inconnue(self):
        with self.assertRaisesRegex(ErreurStudio, "introuvable"):
            self.montage({"scenes": [{"source": "medias/rien.png"}]})
        with self.assertRaisesRegex(ErreurStudio, "s9"):
            self.montage({"scenes": [{"id": "s1", "duree": 1}], "textes": [{"texte": "a", "scene": "s9"}]})

    def test_variante_modifie_un_element_par_son_id(self):
        d = {"scenes": [{"id": "s1", "duree": 2}], "textes": [{"id": "t", "texte": "un"}, {"id": "u", "texte": "deux", "position": "haut"}],
             "variantes": {"B": {"textes": {"t": {"texte": "autre"}, "u": None}}}}
        m = self.montage(d, variante="B")
        self.assertEqual([(c.id, c.d["texte"]) for c in m.calques], [("t", "autre")])

    def test_chaque_cle_est_documentee(self):
        doc = (RACINE_SKILL / "references/format-montage.md").read_text(encoding="utf-8")
        for schema, cles in commun.SCHEMAS.items():
            for cle, regle in cles.items():
                self.assertTrue(f"`{cle}`" in doc, f"{schema}.{cle} absent de format-montage.md")
                for valeur in regle if isinstance(regle, tuple) and isinstance(regle[0], str) else ():
                    self.assertTrue(f"`{valeur}`" in doc, f"valeur {schema}.{cle}={valeur} absente")
        for nom in (*sons.BRUITAGES, *sons.AMBIANCES, *commun.STYLES):
            self.assertTrue(f"`{nom}`" in doc, f"{nom} absent de format-montage.md")


class Minutage(Atelier):
    def test_durees_explicites(self):
        m = self.montage({"scenes": [{"id": "a", "duree": 1.5}, {"id": "b", "source": "medias/compteur.mp4", "debut": 1}]})
        self.assertEqual([(s.debut, s.images) for s in m.scenes], [(0, 45), (45, 60)])

    def test_la_voix_commande_les_scenes(self):
        m = self.montage({
            "scenes": [{"id": "a", "paroles": "Il a reçu une photo de lui, prise demain."}, {"id": "b", "paroles": "Le problème ?"},
                       {"id": "c", "paroles": "Sur la photo, il pleure."}],
            "audio": {"voix": {"fichier": "audio/voix.wav"}}, "sous_titres": True})
        debuts = [s.debut / 30 for s in m.scenes]
        self.assertAlmostEqual(debuts[1], 2.9, delta=0.1)
        self.assertAlmostEqual(debuts[2], 4.0, delta=0.1)
        self.assertAlmostEqual(m.duree, 5.4 + 0.6, delta=0.1)
        self.assertEqual(" ".join(x.mot for x in m.mots).replace("\u00a0", " "), PHRASE)

    def test_plan_muet_loge_dans_un_silence(self):
        scenes = [{"id": "a", "paroles": "Il a reçu une photo de lui, prise demain."}, {"id": "muet", "duree": 0.5},
                  {"id": "b", "paroles": "Le problème ? Sur la photo, il pleure."}]
        voix = {"voix": {"fichier": "audio/voix.wav"}}
        m = self.montage({"scenes": scenes, "audio": voix})
        self.assertAlmostEqual(m.scenes[1].debut / 30, 2.34, delta=0.1)
        scenes[1]["duree"] = 4
        with self.assertRaisesRegex(ErreurStudio, "silence"):
            self.montage({"scenes": scenes, "audio": voix})

    def test_paroles_differentes_de_la_voix(self):
        with self.assertRaisesRegex(ErreurStudio, "ne correspondent pas"):
            self.montage({"scenes": [{"paroles": "Bonjour, voici une recette de gâteau au chocolat très facile."}],
                          "audio": {"voix": {"fichier": "audio/voix.wav"}}})

    def test_une_voix_par_scene(self):
        m = self.montage({"scenes": [{"id": "a", "voix": "audio/voix.wav", "paroles": PHRASE, "avant": 0.5, "apres": 1},
                                     {"id": "b", "duree": 1}], "sous_titres": True})
        self.assertAlmostEqual(m.scenes[0].images / 30, 0.5 + 5.4 + 1, delta=0.1)
        self.assertAlmostEqual(m.mots[0].debut, 0.8, delta=0.1)

    def test_alignement_resiste_aux_nombres_et_aux_elisions(self):
        entendus = [MotDit("l'", 0, .1), MotDit("homme", .1, .5), MotDit("a", .5, .6), MotDit("trente", .6, .9), MotDit("quatre", .9, 1.2), MotDit("ans", 1.2, 1.5)]
        mots = paroles.aligner(["L'homme", "a", "34", "ans."], entendus)
        self.assertAlmostEqual(mots[2].debut, 0.6, delta=0.05)
        self.assertAlmostEqual(mots[3].debut, 1.2, delta=0.05)

    def test_groupes_de_sous_titres(self):
        groupes = paroles.grouper(paroles.repartir(PHRASE, 0, 8))
        textes = [" ".join(m.mot for m in g).replace("\u00a0", " ") for g in groupes]
        self.assertEqual(" ".join(textes), PHRASE)
        self.assertIn("Le problème ?", textes)
        for t in textes[:-1]:
            self.assertFalse(t.lower().endswith((" de", " la", " une", " le")), t)


class ImageRendue(Atelier):
    def test_couleur_fidele_apres_encodage(self):
        m = self.montage({"scenes": [{"source": "medias/uni.png", "duree": 0.5}]})
        sortie = self.dossier / "rendus/couleur.mp4"
        encoder(m, sortie, None)
        ffmpeg("-i", sortie, "-frames:v", 1, "-vf", "scale=in_color_matrix=bt709:in_range=tv:out_range=pc,format=rgb24", self.dossier / "rendus/c.png")
        teinte = np.asarray(Image.open(self.dossier / "rendus/c.png").convert("RGB")).reshape(-1, 3).mean(axis=0)
        self.assertLess(np.abs(teinte - (200, 60, 40)).max(), 3, teinte)

    def test_nombre_images_et_piste_son(self):
        m = self.montage({"scenes": [{"duree": 0.7}, {"duree": 0.8, "transition": "fondu"}, {"source": "medias/uni.png", "duree": 1}]})
        sortie = self.dossier / "rendus/n.mp4"
        encoder(m, sortie, None)
        infos = commun.sonder(sortie)
        self.assertEqual(infos["video"]["images"], 75)
        self.assertAlmostEqual(infos["duree"], 2.5, delta=0.05)
        self.assertIsNotNone(infos["audio"])

    def test_video_lue_a_la_bonne_image(self):
        m = self.montage({"scenes": [{"source": "medias/compteur.mp4", "debut": 1, "duree": 1}]})
        for n in (0, 10, 29, 5):   # y compris un retour en arrière
            valeur = np.asarray(m.image(n)).mean()
            attendu = 16 + 2 * (30 + n)
            self.assertAlmostEqual(valeur, attendu, delta=3, msg=f"image {n}")

    def test_ralenti_et_source_trop_courte(self):
        m = self.montage({"scenes": [{"source": "medias/compteur.mp4", "debut": 0, "duree": 1, "vitesse": 0.5}]})
        self.assertAlmostEqual(np.asarray(m.image(20)).mean(), 16 + 2 * 10, delta=3)
        m = self.montage({"scenes": [{"id": "court", "source": "medias/compteur.mp4", "debut": 2, "duree": 2}]})
        self.assertIn("court", " ".join(m.avertissements))
        self.assertAlmostEqual(np.asarray(m.image(59)).mean(), 16 + 2 * 89, delta=5)

    def test_mouvements(self):
        def bords(mouvement, n):
            m = self.montage({"scenes": [{"source": "medias/rampe.png", "duree": 1, "mouvement": mouvement, "intensite": 0.2}]})
            ligne = np.asarray(m.image(n))[100, :, 0].astype(float)
            return ligne[0], ligne[-1]
        self.assertGreater(bords("zoom-avant", 29)[0], bords("zoom-avant", 0)[0] + 5)
        self.assertLess(bords("zoom-arriere", 29)[0], bords("zoom-arriere", 0)[0] - 5)
        self.assertGreater(bords("pan-droite", 29)[0], bords("pan-droite", 0)[0] + 5)
        self.assertLess(bords("pan-gauche", 29)[0], bords("pan-gauche", 0)[0] - 5)

    def test_accroche_visible_des_la_premiere_image(self):
        for animation in ("pop", "fondu", "glisse-haut", "aucune"):
            m = self.montage({"scenes": [{"duree": 2, "fond": "sombre"}], "textes": [{"texte": "Regarde", "style": "accroche", "animation": animation, "position": "haut"}]})
            self.assertGreater(np.abs(np.asarray(m.image(0)).astype(int) - np.asarray(m.image(0, textes=False))).max(), 150, animation)

    def test_tous_les_formats_et_transitions(self):
        for f in commun.FORMATS:
            m = self.montage({"scenes": [{"source": "medias/uni.png", "duree": 0.6}, *(
                {"source": "medias/rampe.png", "duree": 0.5, "transition": t, "cadrage": c}
                for t, c in zip(commun.TRANSITIONS, commun.CADRAGES * 2))], "textes": [{"texte": "Bonjour *toi*"}]}, format=f, echelle=0.15)
            for s in m.scenes:
                self.assertEqual(m.image(s.debut + 1).size, (m.l, m.h))


class Controle(Atelier):
    def test_zone_cachee_et_chevauchement(self):
        m = self.montage({"scenes": [{"duree": 3, "fond": "sombre"}], "textes": [{"id": "bas", "texte": "Trop bas", "y": 0.93}]})
        self.assertIn("légende", self.messages(m))
        m = self.montage({"scenes": [{"duree": 3, "fond": "sombre"}], "textes": [{"id": "droite", "texte": "Caché", "y": 0.55, "x": 0.85}]})
        self.assertIn("j'aime", self.messages(m))
        m = self.montage({"scenes": [{"duree": 3, "fond": "sombre"}], "textes": [{"id": "a", "texte": "Un texte"}, {"id": "b", "texte": "Un autre"}]})
        self.assertIn("se chevauchent", self.messages(m))
        m = self.montage({"scenes": [{"duree": 3, "fond": "sombre"}], "textes": [{"id": "a", "texte": "Un texte", "position": "haut"}, {"id": "b", "texte": "Un autre", "sous": "a"}]})
        self.assertEqual(self.messages(m), "")

    def test_positions_standard_toujours_visibles(self):
        for f in commun.FORMATS:
            for position in commun.POSITIONS:
                m = self.montage({"scenes": [{"duree": 4, "fond": "sombre"}], "textes": [
                    {"id": "t", "texte": "Il a reçu une photo de lui *prise demain*", "style": "accroche", "position": position}]}, format=f)
                self.assertNotIn("sort de la zone", self.messages(m), f"{f} {position}")

    def test_contraste_lecture_et_nettete(self):
        m = self.montage({"scenes": [{"duree": 3, "fond": "clair"}], "textes": [{"id": "pale", "texte": "Illisible", "style": "titre-clair"}]})
        self.assertIn("se lit mal", self.messages(m))
        m = self.montage({"scenes": [{"duree": 3, "fond": "sombre"}], "textes": [{"id": "vite", "texte": "Une phrase bien trop longue pour ce temps", "duree": 0.8}]})
        self.assertIn("vite", self.messages(m))
        m = self.montage({"scenes": [{"id": "flou", "source": "medias/compteur.mp4", "duree": 1}]})
        self.assertIn("agrandie 4.0 fois", self.messages(m))
        m = self.montage({"scenes": [{"source": "medias/uni.png", "duree": 3}]})
        self.assertIn("première seconde", self.messages(m))


class Depart(Atelier):
    def test_le_montage_de_depart_passe_le_controle(self):
        import importlib.util  # studio.py porte le même nom que le dossier studio/ : on le charge par son chemin
        spec = importlib.util.spec_from_file_location("commande", RACINE_SKILL / "studio.py")
        commande = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(commande)
        self.assertEqual(self.messages(self.montage(commande.MODELE)), "")

    def test_sous_titre_sur_deux_lignes_reste_visible(self):
        m = self.montage({"scenes": [{"source": "medias/uni.png", "paroles": "Extraordinairement silencieusement disparaissait"}],
                          "sous_titres": {"mots_par_ecran": 3}})
        self.assertEqual(self.messages(m), "")


class Son(Atelier):
    def test_sonie_conforme_a_ffmpeg(self):
        son, f = sons.musique("inspirant", 8, 3), self.dossier / "audio/m.wav"
        audio.ecrire_wav(son, f)
        r = subprocess.run(["ffmpeg", "-nostats", "-i", f, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
        mesure = float([l for l in r.splitlines() if "I:" in l][-1].split()[1])
        self.assertAlmostEqual(audio.sonie(son), mesure, delta=0.2)

    def test_mixage_complet(self):
        m = self.montage({"scenes": [{"id": "a", "duree": 4, "fond": "sombre"}, {"id": "b", "duree": 2, "fond": "sombre"}],
                          "audio": {"voix": {"fichier": "audio/voix.wav"}, "musique": {"ambiance": "suspense", "envolee": 4},
                                    "bruitages": [{"son": "impact", "scene": "b"}]}})
        f, v = self.dossier / "rendus/son.wav", self.dossier / "rendus/son.mp4"
        mesures = audio.mixer(m, f)
        self.assertAlmostEqual(mesures["lufs"], -14, delta=1)
        self.assertGreater(mesures["ecart_voix_musique"], 9)
        encoder(m, v, f)
        self.assertEqual([c.message for c in controle.verifier_fichier(v, m, mesures) if c.grave], [])

    def test_musique_coupee_pendant_un_silence_voulu(self):
        d = {"scenes": [{"id": "a", "duree": 3}, {"id": "vide", "duree": 1}, {"id": "c", "duree": 2}],
             "audio": {"musique": {"ambiance": "energique", "silences": ["vide"]}}}
        f = self.dossier / "rendus/silence.wav"
        audio.mixer(self.montage(d), f)
        son = np.abs(audio.decoder(f)).max(axis=1)
        self.assertLess(son[int(3.05 * 48000):int(3.9 * 48000)].max(), 0.01)
        self.assertGreater(son[int(1 * 48000):int(2 * 48000)].max(), 0.1)

    def test_bruitages_audibles_sur_telephone(self):
        for nom in sons.BRUITAGES:
            s = sons.bruitage(nom)
            self.assertFalse(np.isnan(s).any())
            spectre = (np.abs(np.fft.rfft(s, axis=0)) ** 2).sum(axis=1)
            f = np.fft.rfftfreq(len(s), 1 / 48000)
            self.assertGreater(spectre[f > 200].sum() / spectre.sum(), 0.1, nom)

    def test_musique_a_la_duree_exacte(self):
        for nom in sons.AMBIANCES:
            self.assertEqual(len(sons.musique(nom, 7.3, 3)), int(7.3 * 48000))


class Rushes(Atelier):
    def test_coupes_retirent_silences_et_hesitations(self):
        mots = [MotDit("Bonjour", .5, .9), MotDit("euh", 1.0, 1.4), MotDit("Voici", 2.4, 2.7), MotDit("la", 2.7, 2.8), MotDit("suite", 2.8, 3.2)]
        c = analyse.coupes(self.voix, mots)
        self.assertEqual([x["note"] for x in c], ["Bonjour", "Voici la suite"])

    def test_statistiques(self):
        f = self.dossier / "stats.csv"
        f.write_text("date,episode,plateforme,vues,retention_3s,partages\n2026-12-01,ep1,tiktok,1 000,60 %,10\n2026-12-08,ep2,tiktok,2000,\"72,5\",40\n", encoding="utf-8")
        bilan = analyse.bilan_statistiques(analyse.lire_statistiques(f))
        self.assertIn("72.5% contre 60%", bilan)
        self.assertIn("20 contre 10", bilan)
        self.assertIn("Trop peu pour conclure", bilan)
        self.assertIn("Durée moyenne vue : non fourni", bilan)


if __name__ == "__main__":
    unittest.main()
