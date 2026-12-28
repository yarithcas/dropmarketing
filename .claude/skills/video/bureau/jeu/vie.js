/* La vie du bureau : qui va où, qui fait quoi, qui parle à qui. Rien n'est dessiné ici, donc tout se teste sans écran.
   L'état affiché (au travail, t'attend, libre) vient toujours de la base. Le reste est du décor. */
import { SIEGES, OUTILS, VISITES, SEUILS, REUNION, TABLEE, LOISIRS, ENTREE, Grille } from './plan.js';
import { A, TOUS, nom } from './equipe.js';
import { hasard } from './formes.js';

const P = Math.PI, ALLURE = { marche: 1.5, presse: 2.9, joueur: 3 };
const ASSIS = { vigie: ['tape', 'lit', 'tape', 'pense'], plume: ['tape', 'pense', 'tape'], iris: ['ecrit', 'ecrit', 'pense'], echo: ['mixe'], atlas: ['ecrit', 'lit', 'pense'], cut: ['tape', 'tape', 'pense'], viral: ['tape', 'lit', 'pense'], carl: ['tape', 'verifie', 'pense'] };
const PLAISIRS = { cafe: ['boit', 'prend un café'], canape: ['detend', 'souffle sur le canapé'], fauteuil: ['lit', 'lit dans le fauteuil'], babyfoot: ['joue', 'joue au baby-foot'], arrose: ['arrose', 'arrose les plantes'], bavarde: ['bavarde', 'discute'], pause: ['boit', 'fait une pause'] };
/* Petites phrases d'ambiance : jamais un chiffre, jamais une nouvelle. */
const PETITS_MOTS = {
  vigie: [['Tu as une minute ?', 'Pour toi, deux.'], ['Regarde par ma longue-vue.', 'Je vois un pigeon.']],
  plume: [['Et si on commençait par la fin ?', 'Là, tu me tiens.'], ['« Mais » ou « donc » ?', '« Mais », toujours.']],
  iris: [['Trois couleurs, pas une de plus.', 'Promis.'], ['Tu préfères ce rouge ?', "C'est le même, non ?"]],
  echo: [['Chut… écoute.', 'Écoute quoi ?'], ['Dis « déclic ».', 'Déclic.']],
  cut: [['Une seconde de trop.', 'Laquelle ?'], ["J'ai coupé.", 'Encore ?']],
  viral: [['En vertical, toujours.', 'Même le café ?'], ['Tu passes dans mon cadre.', 'Oh, pardon.']],
  carl: [['La rampe est propre.', 'Trois, deux, un…'], ['On vérifie la liste ?', 'Point par point.']],
  atlas: [['Tout va bien ici ?', 'Rien à signaler.'], ['Une seule priorité.', 'Laquelle ?']],
};
const angle = (de, vers) => Math.atan2(vers.x - de.x, vers.z - de.z), ecart = a => Math.atan2(Math.sin(a), Math.cos(a)), dist = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);
export const dureeLecture = texte => Math.max(2.6, Math.min(9, 1.6 + String(texte).length * 0.05));

export class Vie {
  constructor({ graine = 1, calme = false } = {}) {
    this.al = hasard(graine); this.t = 0; this.calme = calme; this.grille = new Grille(); this.prises = new Set();
    this.reunie = null; this.file = []; this.scene = null; this.pousse = null; this.suivi = null;
    this.acteurs = {};
    for (const id of TOUS) {
      const q = id === 'vous' ? { ...ENTREE.dehors, a: P } : SIEGES[id];
      this.acteurs[id] = { id, x: q.x, z: q.z, a: q.a || 0, vitesse: 0, geste: 'attend', assis: id !== 'vous', objet: null, parle: false, regard: 0, bulle: null, etat: 'repos', tache: '', etapes: [], etape: null, chemin: null, reste: 0, carton: null, bloque: 0 };
      if (id !== 'vous') { const e = this.auPoste(this.acteurs[id]); this.commencer(this.acteurs[id], { ...e, duree: 3 + this.al() * 14 }); }
    }
  }
  hasard(liste) { return liste[Math.floor(this.al() * liste.length)]; }
  entre(a, b) { return a + this.al() * (b - a); }

  /* ---------- Que faire maintenant ? ---------- */
  auPoste(a, long = 1) { return { va: { ...SIEGES[a.id], assis: 1 }, geste: this.hasard(ASSIS[a.id]), duree: this.entre(7, 13) * long, phrase: this.hasard(A[a.id].metier), chezSoi: 1 }; }
  aLOutil(a) { const o = OUTILS[a.id]; return { va: o, geste: o.geste, duree: this.entre(7, 13), phrase: A[a.id].outil, chezSoi: 1 }; }
  choisir(a) {
    if (a.etat === 'attente') return { va: { ...SEUILS[a.id], a: 0 }, geste: 'attention', duree: 14, phrase: "t'attend devant sa porte" };
    if (a.etat === 'travail') { a.tour = (a.tour || 0) + 1; return a.tour % 3 ? this.auPoste(a) : this.aLOutil(a); }
    const d = this.al();
    if (d < 0.72) return this.auPoste(a, 1.5); // à la demande de l'actionnaire : au travail, peu de pauses
    if (d < 0.92) return this.aLOutil(a);
    if (d < 0.95) { const e = this.loisir(a); if (e) return e; }
    return this.visite(a) || this.auPoste(a);
  }
  libres(sauf) { return Object.values(this.acteurs).filter(b => b.id !== 'vous' && b.id !== sauf && (b.etat === 'repos' || b.etat === 'termine') && !b.occupe && !b.etapes.length && (b.etape?.chezSoi || b.etape?.va?.nom === 'pause')); }
  loisir(a) {
    const choix = LOISIRS.map((l, n) => ({ ...l, n })).filter(l => l.places.some((_, i) => !this.prises.has(l.n + ':' + i)) && (!l.ensemble || l.places.every((_, i) => !this.prises.has(l.n + ':' + i))));
    if (!choix.length) return null;
    const l = this.hasard(choix), [geste, phrase] = PLAISIRS[l.nom], etape = (i, avec) => ({ va: { ...l.places[i], nom: l.nom }, place: l.n + ':' + i, geste, duree: this.entre(9, 17), phrase: avec ? `${phrase} avec ${nom(avec)}` : phrase, avec });
    if (l.ensemble) {
      const amis = this.libres(a.id); if (!amis.length) return null;
      const b = this.hasard(amis), e = etape(0, b.id), f = { ...etape(1, a.id), duree: e.duree }; this.lacher(b); b.etape = b.chemin = null; b.etapes = [f]; return e;
    }
    return etape(l.places.findIndex((_, i) => !this.prises.has(l.n + ':' + i)));
  }
  /* Une visite de politesse chez un collègue libre. */
  visite(a) {
    const chez = this.libres(a.id).filter(b => b.etape?.va?.assis && b.etape.chezSoi && !b.chemin); if (!chez.length) return null;
    const b = this.hasard(chez), [q, r] = this.hasard(PETITS_MOTS[a.id]), d = { fini: false }; b.occupe = d;
    this.interrompre(b, [{ va: { ...SIEGES[b.id], assis: 1 }, geste: 'ecoute', duree: 24, vers: a.id, tantQue: () => !d.fini, phrase: `reçoit ${nom(a.id)}` }, { geste: 'parle', dit: r, duree: 2.6, vers: a.id, phrase: `répond à ${nom(a.id)}`, apres: () => { b.occupe = null; } }]);
    a.etapes.push({ geste: 'rit', duree: 2.8, vers: b.id, phrase: `discute avec ${nom(b.id)}` });
    return { va: VISITES[b.id], geste: 'parle', dit: q, duree: 2.8, vers: b.id, phrase: `passe voir ${nom(b.id)}`, apres: () => { d.fini = true; } };
  }

  /* ---------- Une étape : y aller, puis la vivre ---------- */
  lacher(a) { if (a.etape?.place) this.prises.delete(a.etape.place); }
  interrompre(a, etapes) { this.lacher(a); a.etape = a.chemin = null; a.etapes = etapes; a.objet = null; }
  commencer(a, e) {
    this.lacher(a); a.etape = e; a.reste = e.duree ?? 5; a.attente = 0; if (e.place) this.prises.add(e.place);
    const va = e.va;
    if (!va || dist(a, va) < 0.06) return this.arriver(a);
    if (this.calme) { a.x = va.x; a.z = va.z; return this.arriver(a); }
    const route = this.grille.chemin(a, va); if (!route) { a.x = va.x; a.z = va.z; return this.arriver(a); }
    const sortie = this.grille.proche(a.x, a.z); a.chemin = dist(a, sortie) > 0.12 ? [sortie, ...route] : route; if (va.assis || dist(a.chemin.at(-1), va) > 0.03) a.chemin.push({ x: va.x, z: va.z });
    a.assis = false; a.parle = false; a.geste = 'attend'; a.objet = e.porte || null; a.bloque = 0;
  }
  arriver(a) {
    const e = a.etape; a.chemin = null; a.vitesse = 0; a.assis = !!(e.va ? e.va.assis : a.assis); a.geste = e.avec ? 'attend' : e.geste || 'attend'; a.objet = e.objet || null; a.bloque = 0;
    if (this.calme && e.va?.a !== undefined) a.a = e.va.a;
    if (e.dit) this.dire(a.id, e.dit, e.genre || 'mot', a.reste); a.parle = !!e.dit; e.arrive?.();
  }
  dire(id, texte, genre = 'mot', duree = dureeLecture(texte)) { this.acteurs[id].bulle = { texte, genre, fin: this.t + duree }; }

  /* ---------- Vraies nouvelles de l'équipe ---------- */
  /* etats : { plume: {etat, tache} }. Un changement prend effet tout de suite. */
  etats(liste) {
    for (const [id, { etat, tache }] of Object.entries(liste)) {
      const a = this.acteurs[id]; if (!a || id === 'vous') continue;
      const change = a.etat !== etat; a.etat = etat; a.tache = tache || '';
      if (change && !this.reunie && !a.occupe) this.interrompre(a, []);
    }
  }
  /* Un échange enregistré par l'équipe : l'un se lève et va parler à l'autre. */
  dialogue(d) { if (this.acteurs[d.de] && d.de !== d.vers && this.file.length < 12) this.file.push(d); }
  jouer(d) {
    const a = this.acteurs[d.de], b = d.vers && this.acteurs[d.vers], duree = dureeLecture(d.texte), scene = { ...d, fini: false }; this.scene = scene;
    const fin = () => { scene.fini = true; a.occupe = null; if (b) b.occupe = null; this.scene = null; }; a.occupe = scene; if (b) b.occupe = scene;
    if (b && b.id !== 'vous') this.interrompre(b, [{ va: { ...SIEGES[b.id], assis: 1 }, geste: 'ecoute', duree: 45, vers: a.id, tantQue: () => !scene.fini, presse: 1, phrase: `écoute ${nom(a.id)}` }, { geste: 'pense', duree: 2.4, phrase: 'réfléchit' }]);
    this.interrompre(a, [{ va: b ? (b.id === 'vous' ? this.aCote(b) : VISITES[b.id]) : { x: 0, z: -0.35, a: 0 }, vers: b?.id, porte: d.genre === 'travail' ? 'dossier' : null, geste: 'parle', dit: d.texte, genre: d.genre, duree, presse: 1, phrase: b ? `parle à ${nom(b.id)}` : "parle à l'équipe", apres: fin, arrive: d.arrive }]);
    scene.limite = this.t + 40; scene.fin = fin;
  }
  aCote(b) { const q = this.grille.proche(b.x + Math.sin(b.a) * 0.95, b.z + Math.cos(b.a) * 0.95) || b; return { x: q.x, z: q.z, a: angle(q, b) }; }

  /* ---------- La réunion ---------- */
  reunir() {
    this.file = []; this.scene = null; this.pousse = null; this.reunie = { parle: null, debout: null };
    for (const id of TABLEE) { const a = this.acteurs[id]; a.occupe = null; a.bulle = null; a.carton = null; this.interrompre(a, []); this.commencer(a, { va: { ...REUNION[id], assis: 1 }, geste: 'ecoute', duree: Infinity, presse: 1, enReunion: 1, phrase: 'est en réunion' }); }
  }
  assis(id) { const a = this.acteurs[id]; return !!this.reunie && !a.chemin && !!a.etape?.enReunion; }
  presents() { return TABLEE.filter(i => this.assis(i)).length; }
  parler(id) { if (this.reunie) this.reunie.parle = id || null; }
  voter(votes) { for (const id of TABLEE) this.acteurs[id].carton = votes?.[id] || null; }
  disperser() {
    if (!this.reunie) return; this.reunie = null;
    for (const id of TABLEE) { const a = this.acteurs[id]; a.carton = null; a.parle = false; a.bulle = null; if (id === 'vous') { const q = this.grille.proche(a.x, a.z); this.interrompre(a, [{ va: { x: q.x, z: q.z, a: 0 }, geste: 'attend', duree: Infinity }]); } else this.interrompre(a, [{ geste: 'ecoute', duree: this.entre(0.1, 3) }, this.auPoste(a)]); }
  }

  /* ---------- L'actionnaire, joué par l'utilisateur ---------- */
  aller(x, z) { if (this.reunie) return false; const v = this.acteurs.vous, q = this.grille.proche(x, z, 2.4); if (!q) return false; this.suivi = null; this.interrompre(v, []); this.commencer(v, { va: { x: q.x, z: q.z }, geste: 'attend', duree: Infinity }); return true; }
  /* L'actionnaire va voir quelqu'un, qui s'arrête et l'attend. « tenir » : jusqu'à liberer(). */
  allerVoir(id, tenir = false) {
    const v = this.acteurs.vous, b = this.acteurs[id]; if (this.reunie || !b || b === v) return false; this.liberer();
    const chezLui = b.etape?.va?.assis && b.etape.chezSoi && !b.chemin, visite = { fini: false }, long = tenir ? Infinity : 20; if (b.occupe && tenir && this.scene) this.scene.fin();
    const q = chezLui || this.grille.libre(b.x, b.z) ? { x: b.x, z: b.z } : this.grille.proche(b.x, b.z), cote = tenir && !chezLui && [1.05, -1.05].map(d => ({ x: q.x + d, z: q.z + 0.15 })).find(p => this.grille.libre(p.x, p.z) && this.grille.chemin(v, p)); // côte à côte, vus de profil
    if (!b.occupe || tenir) { b.occupe = visite; const assis = b.assis; this.interrompre(b, [{ ...(chezLui ? {} : { va: q }), geste: 'ecoute', duree: long, vers: 'vous', tantQue: () => !visite.fini, tete: tenir, phrase: 'te parle', apres: () => { if (b.occupe === visite) b.occupe = null; } }]); b.assis = assis && !!chezLui; }
    this.interrompre(v, []); this.commencer(v, { va: chezLui ? VISITES[id] : cote || this.aCote({ ...b, ...q }), geste: 'attend', duree: tenir ? Infinity : 9, vers: id, tete: tenir, tantQue: () => !visite.fini, apres: () => { visite.fini = true; } }); v.etapes = [{ geste: 'attend', duree: Infinity }]; this.visiteTenue = tenir ? visite : null; return true;
  }
  liberer() { if (this.visiteTenue) { this.visiteTenue.fini = true; this.visiteTenue = null; } for (const a of Object.values(this.acteurs)) a.enVoix = false; }
  arrive() { const v = this.acteurs.vous; return !v.chemin && !!v.etape; }
  entrer() { const v = this.acteurs.vous; this.interrompre(v, []); this.commencer(v, { va: { ...ENTREE.dedans, a: 0 }, geste: 'salue', duree: 3.2, phrase: 'entre' }); v.etapes = [{ geste: 'attend', duree: Infinity }]; }
  pousser(dx, dz) { const n = Math.hypot(dx, dz); this.pousse = n > 0.01 && !this.reunie ? { x: dx / n, z: dz / n } : null; }
  voisin(portee = 1.75) { const v = this.acteurs.vous; let mieux = null, min = portee; for (const a of Object.values(this.acteurs)) if (a !== v) { const d = dist(a, v); if (d < min) { min = d; mieux = a.id; } } return mieux; }

  /* ---------- Le temps passe ---------- */
  maj(dt) {
    this.t += dt;
    if (this.scene && this.t > this.scene.limite) this.scene.fin();
    if (!this.reunie && !this.scene && this.file.length) { const n = this.file.findIndex(d => this.acteurs[d.de]); if (n >= 0) this.jouer(this.file.splice(n, 1)[0]); }
    for (const a of Object.values(this.acteurs)) this.vivre(a, dt);
  }
  vivre(a, dt) {
    if (a.bulle && this.t > a.bulle.fin) a.bulle = null;
    if (a.id === 'vous' && this.pousse) { this.piloter(a, dt); return; }
    if (!a.etape) { const e = a.etapes.shift() || (a.id === 'vous' ? { geste: 'attend', duree: Infinity } : this.choisir(a)); this.commencer(a, e); }
    const e = a.etape;
    if (a.chemin) this.marcher(a, dt);
    else {
      a.vitesse = 0;
      const b = e.vers && this.acteurs[e.vers], cap = b && !a.assis ? angle(a, b) : e.va?.a;
      if (cap !== undefined) a.a += ecart(cap - a.a) * (1 - Math.exp(-dt * 9));
      if (e.avec) { // à deux : le premier arrivé attend l'autre
        const ami = this.acteurs[e.avec], la = !ami.chemin && ami.etape?.avec === a.id; if (!la && (a.attente += dt) < 16) { a.geste = 'attend'; a.regard = 0; return; } if (!la) a.reste = 0; else a.geste = e.geste;
      }
      a.reste -= dt;
      if (a.reste <= 0 || (e.tantQue && !e.tantQue())) { a.parle = false; const apres = e.apres; this.lacher(a); a.etape = null; a.objet = null; apres?.(); return; }
    }
    this.regarder(a, e);
    if (e.tete && !a.chemin) { a.parle = !!a.enVoix; a.geste = a.enVoix ? 'parle' : 'ecoute'; }
    if (this.reunie && e.enReunion && !a.chemin) { const moi = this.reunie.parle === a.id; a.parle = moi; a.assis = !(moi && a.id === 'vous'); a.geste = a.carton && !moi ? 'vote' : moi ? 'parle' : 'ecoute'; }
  }
  regarder(a, e) {
    let b = null; const v = this.acteurs.vous;
    if (this.reunie) { if (e.enReunion && !a.chemin && this.reunie.parle && this.reunie.parle !== a.id) b = this.acteurs[this.reunie.parle]; }
    else if (e.vers) b = this.acteurs[e.vers];
    else if (a !== v && !a.chemin && dist(a, v) < 2.3) b = v; // on lève la tête quand l'actionnaire passe
    if (!b) { a.regard = 0; return; }
    const r = ecart(angle(a, b) - a.a); a.regard = Math.abs(r) > 2.2 ? 0 : Math.max(-1.1, Math.min(1.1, r));
  }
  marcher(a, dt) {
    const but = a.chemin[0], d = dist(a, but), veut = (a.id === 'vous' ? ALLURE.joueur : a.etape.presse ? ALLURE.presse : ALLURE.marche) * (a.chemin.length === 1 ? Math.min(1, 0.35 + d) : 1);
    a.vitesse += (veut - a.vitesse) * (1 - Math.exp(-dt * 7)); let pas = Math.max(0.25, a.vitesse) * dt;
    if (d <= pas + 0.015) { a.x = but.x; a.z = but.z; a.chemin.shift(); if (!a.chemin.length) this.arriver(a); return; }
    let dx = (but.x - a.x) / d, dz = (but.z - a.z) / d; a.a += ecart(Math.atan2(dx, dz) - a.a) * (1 - Math.exp(-dt * 11));
    // On s'écarte un peu de ceux qu'on croise, sans jamais se bloquer.
    if (a.chemin.length > 1 || d > 0.7) for (const b of Object.values(this.acteurs)) if (b !== a && !b.assis) { const r = dist(a, b); if (r < 0.62 && r > 0.001) { const f = (0.62 - r) * 1.6; dx += (a.x - b.x) / r * f - dz * 0.35 * f; dz += (a.z - b.z) / r * f + dx * 0.35 * f; } }
    const n = Math.hypot(dx, dz) || 1, x = a.x + dx / n * pas, z = a.z + dz / n * pas;
    if (this.grille.libre(x, z) || !this.grille.libre(a.x, a.z) || a.chemin.length === 1) { a.x = x; a.z = z; } else { a.x += (but.x - a.x) / d * pas; a.z += (but.z - a.z) / d * pas; }
    if ((a.bloque += dt) > 30) { const f = a.chemin.at(-1); a.x = f.x; a.z = f.z; this.arriver(a); }
  }
  piloter(a, dt) {
    if (a.etape) { this.lacher(a); a.etape = null; a.etapes = []; } a.chemin = null;
    if (!this.grille.libre(a.x, a.z)) { const q = this.grille.proche(a.x, a.z); a.x = q.x; a.z = q.z; }
    a.vitesse += (ALLURE.joueur - a.vitesse) * (1 - Math.exp(-dt * 8)); const pas = a.vitesse * dt, { x, z } = this.pousse; a.assis = false; a.geste = 'attend'; a.regard = 0;
    if (this.grille.libre(a.x + x * pas, a.z + z * pas)) { a.x += x * pas; a.z += z * pas; } else if (this.grille.libre(a.x + x * pas, a.z)) a.x += x * pas; else if (this.grille.libre(a.x, a.z + z * pas)) a.z += z * pas; else a.vitesse = 0;
    a.a += ecart(Math.atan2(x, z) - a.a) * (1 - Math.exp(-dt * 12));
  }
  /* Ce que fait quelqu'un, en quelques mots. */
  activite(id) { const a = this.acteurs[id]; if (this.reunie) return a.chemin ? 'arrive en réunion' : 'est en réunion'; return a.etat === 'travail' && !a.occupe && a.tache ? a.tache : a.etape?.phrase || 'se déplace'; }
  /* Ce que le décor a besoin de savoir. */
  ambiance() { const la = id => { const a = this.acteurs[id]; return !a.chemin && !!a.etape?.chezSoi; }, jeu = Object.values(this.acteurs).filter(a => !a.chemin && a.etape?.va?.nom === 'babyfoot'); return { echo: la('echo'), cut: la('cut'), babyfoot: jeu.length === 2 }; }
}
