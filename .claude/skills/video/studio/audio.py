"""Mixage : voix devant, musique qui s'efface quand on parle, bruitages calés, niveau final normalisé."""
from __future__ import annotations

import subprocess
from pathlib import Path

import numpy as np

from .commun import ErreurStudio, executer, sonder, verifier_cles
from .sons import CRETE, FE, bruitage, musique

CIBLE_LUFS = -14.0       # niveau courant des plateformes
CRETE_MAX = -1.0         # dBTP
NIVEAU_VOIX = -16.0      # LUFS de la voix avant le réglage final


def gain(db: float) -> float:
    return 10 ** (db / 20)


def decoder(fichier: Path, debut: float = 0, duree: float | None = None, vitesse: float = 1.0,
            filtres: str | None = None) -> np.ndarray:
    """N'importe quel son, en stéréo 48 kHz flottant."""
    commande = ["ffmpeg", "-v", "error", "-nostdin"]
    if debut:
        commande += ["-ss", f"{debut:.4f}"]
    if duree:
        commande += ["-t", f"{duree * vitesse:.4f}"]
    commande += ["-i", str(fichier), "-vn"]
    chaine = [filtres] if filtres else []
    reste = vitesse
    while reste > 2:
        chaine.append("atempo=2")
        reste /= 2
    while reste < 0.5:
        chaine.append("atempo=0.5")
        reste /= 0.5
    if abs(reste - 1) > 1e-3:
        chaine.append(f"atempo={reste:.5f}")
    if chaine:
        commande += ["-af", ",".join(chaine)]
    brut = executer(commande + ["-ac", "2", "-ar", str(FE), "-f", "f32le", "-"]).stdout
    return np.frombuffer(brut, dtype=np.float32).reshape(-1, 2).copy()


def _ponderer(son: np.ndarray) -> np.ndarray:
    """Pondération K de la norme ITU-R BS.1770, appliquée dans le domaine des fréquences."""
    n = len(son)
    z = np.exp(-2j * np.pi * np.fft.rfftfreq(n, 1 / FE) / FE)
    plateau = (1.53512485958697 - 2.69169618940638 * z + 1.19839281085285 * z ** 2) / (
        1 - 1.69065929318241 * z + 0.73248077421585 * z ** 2)
    grave = (1 - 2 * z + z ** 2) / (1 - 1.99004745483398 * z + 0.99007225036621 * z ** 2)
    return np.fft.irfft(np.fft.rfft(son, axis=0) * (plateau * grave)[:, None], n, axis=0)


def sonie(son: np.ndarray, masque: np.ndarray | None = None) -> float:
    """Niveau perçu en LUFS (blocs de 400 ms, silences écartés). « masque » restreint à certains instants."""
    if len(son) < FE * 0.4:
        son = np.vstack([son, np.zeros((int(FE * 0.4) - len(son) + 1, 2), dtype=son.dtype)])
    energie = (_ponderer(son) ** 2).sum(axis=1)
    cumul = np.concatenate([[0], np.cumsum(energie)])
    bloc, pas = int(0.4 * FE), int(0.1 * FE)
    departs = np.arange(0, len(energie) - bloc + 1, pas)
    puissances = (cumul[departs + bloc] - cumul[departs]) / bloc
    if masque is not None:
        utiles = np.array([masque[d:d + bloc].mean() > 0.6 for d in departs])
        puissances = puissances[utiles[: len(puissances)]]
    niveaux = -0.691 + 10 * np.log10(np.maximum(puissances, 1e-12))
    garde = puissances[niveaux > -70]
    if not len(garde):
        return -120.0
    seuil = -0.691 + 10 * np.log10(garde.mean()) - 10
    garde = puissances[niveaux > max(-70, seuil)]
    return float(-0.691 + 10 * np.log10(garde.mean())) if len(garde) else -120.0


def _presence(voix: np.ndarray) -> np.ndarray:
    """1 quand on parle, 0 sinon, avec une descente rapide et une remontée lente de la musique."""
    pas = FE // 100
    n = len(voix) // pas + 1
    abso = np.abs(voix).max(axis=1)
    abso = np.pad(abso, (0, n * pas - len(abso)))
    niveau = np.sqrt((abso.reshape(n, pas) ** 2).mean(axis=1))
    parle = niveau > max(1e-4, np.percentile(niveau[niveau > 1e-4], 90) * 0.06) if (niveau > 1e-4).any() else niveau > 1
    avance = np.concatenate([parle[8:], np.zeros(8, bool)]) | parle       # la musique s'efface juste avant le mot
    tenue, reste = np.zeros(n), 0
    for i, p in enumerate(avance):
        reste = 28 if p else max(0, reste - 1)
        tenue[i] = 1.0 if reste else 0.0
    sortie, v = np.zeros(n), 0.0
    for i, cible in enumerate(tenue):
        v += (cible - v) * (0.18 if cible > v else 0.035)
        sortie[i] = v
    return np.interp(np.arange(len(voix)) / pas, np.arange(n), sortie).astype(np.float32)


def _ajouter(bus: np.ndarray, son: np.ndarray, a: float, g: float = 1.0) -> None:
    i = round(a * FE)
    if i < 0:
        son, i = son[-i:], 0
    bout = son[: max(0, len(bus) - i)]
    bus[i:i + len(bout)] += bout * g


def mixer(m, sortie: Path) -> dict | None:
    """Construit la bande-son d'un montage. Renvoie les mesures utiles au contrôle, ou None sans son."""
    reglages = m.d.get("audio", {})
    verifier_cles(reglages, "audio", "audio")
    n = int(round(m.duree * FE))
    voix, fond, effets, zique = (np.zeros((n, 2), dtype=np.float32) for _ in range(4))
    nettoyage = "highpass=f=75,acompressor=threshold=0.09:ratio=2.4:attack=8:release=140"

    prises = []   # (son, instant, volume)
    for fichier, debut, d in m.pistes_voix():
        prises.append((decoder(fichier, filtres=nettoyage), debut, d.get("volume", 0)))
    for s in m.scenes:
        t0, longueur = s.debut / m.ips, s.images / m.ips
        if s.voix:
            prises.append((decoder(s.voix, filtres=nettoyage), s.debut_voix, s.d.get("volume", 0)))
        garde = s.d.get("garder_son")
        if garde and s.genre == "video":
            if not sonder(s.source)["audio"]:
                m.avertissements.append(f"{s.id} : {s.source.name} n'a pas de son à garder.")
                continue
            son = decoder(s.source, float(s.d.get("debut", 0)), longueur, float(s.d.get("vitesse", 1)),
                          nettoyage if garde == "voix" else None)[: round(longueur * FE)]
            k = min(len(son) // 2, int(0.02 * FE))    # évite les claquements aux coupes
            if k:
                son[:k] *= np.linspace(0, 1, k)[:, None]
                son[-k:] *= np.linspace(1, 0, k)[:, None]
            if garde == "voix":
                prises.append((son, t0, s.d.get("volume", 0)))
            else:
                _ajouter(fond, son, t0, gain(-22 - max(-60.0, sonie(son)) + s.d.get("volume", 0)))
    if prises:
        # Même niveau d'ensemble, sans remonter un chuchotement au volume d'un cri.
        niveaux = [sonie(p[0]) for p in prises]
        moyenne = sonie(np.vstack([p[0] for p in prises]))
        for (son, a, volume), niveau in zip(prises, niveaux):
            correction = float(np.clip(moyenne - niveau, -5, 5)) * 0.7
            _ajouter(voix, son, a, gain(NIVEAU_VOIX - moyenne + correction + volume))

    presence = _presence(voix) if prises else np.zeros(n, dtype=np.float32)

    d = reglages.get("musique")
    if d:
        verifier_cles(d, "musique", "audio.musique")
        if d.get("fichier"):
            morceau = decoder(m.chemin(d["fichier"], "audio.musique"), float(d.get("depart", 0)))
            if len(morceau) < n:   # morceau trop court : repris en boucle, avec un fondu
                fondu = min(FE, len(morceau) // 4)
                while len(morceau) < n:
                    tete = morceau[: n].copy()
                    rampe = np.linspace(0, 1, fondu)[:, None]
                    jonction = morceau[-fondu:] * (1 - rampe) + tete[:fondu] * rampe
                    morceau = np.vstack([morceau[:-fondu], jonction, tete[fondu:]])
            morceau = morceau[:n].copy()
            k = min(n, FE)
            morceau[-k:] *= np.linspace(1, 0, k)[:, None]
        elif d.get("ambiance"):
            morceau = musique(d["ambiance"], m.duree, d.get("envolee"))
        else:
            raise ErreurStudio("audio.musique : donner « ambiance » (fabriquée) ou « fichier ».")
        niveau = d.get("niveau", -8 if prises else 0)
        courbe = np.ones(n, dtype=np.float32)
        for coupe in d.get("silences", []):
            if isinstance(coupe, str):
                s = next((s for s in m.scenes if s.id == coupe), None)
                if s is None:
                    raise ErreurStudio(f"audio.musique.silences : scène « {coupe} » inconnue.")
                a, b = s.debut / m.ips, (s.debut + s.images) / m.ips
            else:
                a, b = map(float, coupe)
            t = np.arange(n) / FE
            courbe = np.minimum(courbe, np.clip(np.maximum((a - t) / 0.12, (t - b) / 0.05), 0, 1).astype(np.float32))
        baisse = gain(-float(d.get("attenuation", 9)))
        volume = gain(NIVEAU_VOIX - sonie(morceau) + niveau) * courbe * (1 - presence * (1 - baisse))
        _ajouter(zique, morceau * volume[: len(morceau), None], 0)

    for i, d in enumerate(reglages.get("bruitages", [])):
        ou = f"bruitage {i + 1}"
        verifier_cles(d, "bruitage", ou)
        if d.get("scene"):
            s = next((s for s in m.scenes if s.id == d["scene"]), None)
            if s is None:
                raise ErreurStudio(f"{ou} : scène « {d['scene']} » inconnue.")
            a = s.debut / m.ips + float(d.get("decalage", 0))
        else:
            a = float(d.get("a", 0)) + float(d.get("decalage", 0))
        if a >= m.duree:
            m.avertissements.append(f"{ou} : posé à {a:.1f} s, après la fin de la vidéo ({m.duree:.1f} s).")
        if d.get("fichier"):
            son = decoder(m.chemin(d["fichier"], ou), duree=d.get("duree"))
            son = son / max(1e-6, float(np.abs(son).max())) * CRETE
        elif d.get("son"):
            son = bruitage(d["son"], d.get("duree"))
        else:
            raise ErreurStudio(f"{ou} : donner « son » ou « fichier ».")
        _ajouter(effets, son, a, gain(d.get("volume", 0)))

    mixe = voix + fond + zique + effets
    if not np.abs(mixe).max() > 1e-5:
        return None
    # Un son franc ne doit pas écraser le reste : le limiteur final travaille peu si le mixage est propre.
    mixe *= gain(CIBLE_LUFS - sonie(mixe))
    for _ in range(2):
        limite = _limiter(mixe)
        ecart = CIBLE_LUFS - sonie(limite)
        if abs(ecart) < 0.4 or ecart > 6:
            break
        mixe *= gain(ecart)
    limite = limite[:n] if len(limite) >= n else np.vstack([limite, np.zeros((n - len(limite), 2), np.float32)])
    executer(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", FE, "-ac", 2, "-i", "-", "-c:a", "pcm_s24le", sortie],
             limite.astype("<f4").tobytes())
    mesures = {"lufs": sonie(limite), "duree": n / FE, "voix": bool(prises), "musique": bool(reglages.get("musique"))}
    if prises and reglages.get("musique"):
        parle = presence > 0.8
        mesures["ecart_voix_musique"] = sonie(voix, parle) - sonie(zique + fond, parle)
    return mesures


def _limiter(son: np.ndarray) -> np.ndarray:
    """Limiteur à crête vraie : le signal est suréchantillonné quatre fois avant d'être retenu."""
    p = subprocess.run(
        ["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(FE), "-ac", "2", "-i", "-", "-af",
         f"aresample=192000,alimiter=level=false:limit={gain(CRETE_MAX - 0.4):.4f}:attack=3:release=60,aresample={FE}",
         "-f", "f32le", "-"], input=son.astype("<f4").tobytes(), capture_output=True)
    if p.returncode:
        raise ErreurStudio("Le limiteur audio a échoué : " + p.stderr.decode("utf-8", "replace")[-300:])
    return np.frombuffer(p.stdout, dtype=np.float32).reshape(-1, 2).copy()


def ecrire_wav(son: np.ndarray, sortie: Path) -> None:
    executer(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", FE, "-ac", 2, "-i", "-", sortie],
             np.asarray(son, dtype="<f4").tobytes())
