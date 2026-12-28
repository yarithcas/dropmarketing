/* Le plan de l'étage : pièces, murs, meubles, places, et le calcul des chemins.
   Unité : le mètre. x va vers la droite, z vers la caméra. Aucun dessin ici : tout se teste sans écran. */

export const BORDS = { x0: -10.6, x1: 10.6, z0: -9.6, z1: 9.4 };

export const PIECES = {
  vigie:   { x0: -10.6, x1: -5.3, z0: -9.6, z1: -4.7 },
  plume:   { x0: -5.3,  x1: 0,    z0: -9.6, z1: -4.7 },
  iris:    { x0: 0,     x1: 5.3,  z0: -9.6, z1: -4.7 },
  echo:    { x0: 5.3,   x1: 10.6, z0: -9.6, z1: -4.7 },
  atlas:   { x0: -10.6, x1: -5,   z0: -3.1, z1: 1.8 },
  cut:     { x0: 5,     x1: 10.6, z0: -3.1, z1: 1.8 },
  carl:    { x0: -10.6, x1: -5,   z0: 3.3,  z1: 9.4 },
  viral:   { x0: 5,     x1: 10.6, z0: 3.3,  z1: 9.4 },
  reunion: { x0: -3.5,  x1: 3.5,  z0: 3.3,  z1: 9.4 },
  detente: { x0: -3.5,  x1: 3.5,  z0: -3.1, z1: 1.8 },
};

/* Murs : « h » le long de x, « v » le long de z. Les portes sont les trous entre deux morceaux. */
export const EPAIS = 0.14, BAS = 1, HAUT = 2.7;
const h = (z, x0, x1, haut = BAS, genre = 'mur') => ({ sens: 'h', z, x0, x1, haut, genre });
const v = (x, z0, z1, haut = BAS, genre = 'mur') => ({ sens: 'v', x, z0, z1, haut, genre });
export const MURS = [
  h(-9.6, -10.6, 10.6, HAUT), v(-10.6, -9.6, -4.7, HAUT), v(10.6, -9.6, -4.7, HAUT),
  v(-10.6, -4.7, 9.4), v(10.6, -4.7, 9.4),
  v(-5.3, -9.6, -4.7), v(0, -9.6, -4.7), v(5.3, -9.6, -4.7),
  h(-4.7, -10.6, -6.9), h(-4.7, -5.7, -4.9), h(-4.7, -3.7, 0.4), h(-4.7, 1.6, 5.7), h(-4.7, 6.9, 10.6),
  h(-3.1, -10.6, -5), h(-3.1, 5, 10.6), h(1.8, -10.6, -5), h(1.8, 5, 10.6),
  v(-5, -3.1, -0.3), v(-5, 0.9, 1.8), v(5, -3.1, -0.3), v(5, 0.9, 1.8),
  h(3.3, -10.6, -5), h(3.3, 5, 10.6),
  v(-5, 3.3, 3.9), v(-5, 5.1, 9.4), v(5, 3.3, 3.9), v(5, 5.1, 9.4),
  h(3.3, -3.5, 1.4, BAS, 'verre'), h(3.3, 2.8, 3.5, BAS, 'verre'),
  v(-3.5, 3.3, 9.4, BAS, 'verre'), v(3.5, 3.3, 9.4, BAS, 'verre'),
  h(9.4, -10.6, 3.65), h(9.4, 4.85, 10.6),
];
/* Les encadrements de porte : milieu et sens du passage. */
export const PORTES = [
  { de: 'vigie', x: -6.3, z: -4.7, sens: 'h' }, { de: 'plume', x: -4.3, z: -4.7, sens: 'h' }, { de: 'iris', x: 1, z: -4.7, sens: 'h' }, { de: 'echo', x: 6.3, z: -4.7, sens: 'h' },
  { de: 'atlas', x: -5, z: 0.3, sens: 'v' }, { de: 'cut', x: 5, z: 0.3, sens: 'v' },
  { de: 'carl', x: -5, z: 4.5, sens: 'v' }, { de: 'viral', x: 5, z: 4.5, sens: 'v' },
  { de: 'reunion', x: 2.1, z: 3.3, sens: 'h', large: 1.4 }, { de: 'entree', x: 4.25, z: 9.4, sens: 'h' },
];

/* Meubles : type, centre, largeur (x), profondeur (z). Le décor les dessine, la grille les contourne. */
const m = (type, x, z, l, p, plus = {}) => ({ type, x, z, l, p, ...plus });
const P = Math.PI;
export const MEUBLES = [
  // Vigie : un poste d'observation
  m('bureau', -8.35, -6.9, 2.1, 0.85, { qui: 'vigie' }), m('chaise', -8.35, -7.72, 0.5, 0.5, { qui: 'vigie' }),
  m('telescope', -6.05, -8.65, 0.8, 0.8), m('radar', -9.35, -9.25, 1.4, 0.4), m('commode', -10.28, -6.8, 0.45, 1.5), m('plante', -10.1, -5.25, 0.55, 0.55),
  // Plume : une table d'écrivain
  m('bureau', -2.2, -6.9, 2.1, 0.9, { qui: 'plume' }), m('chaise', -2.2, -7.75, 0.5, 0.5, { qui: 'plume' }),
  m('liege', -3.75, -9.42, 2.2, 0.16), m('bibliotheque', -0.95, -9.3, 1.5, 0.4), m('fauteuil', -4.72, -7.2, 0.8, 0.8, { ry: P / 2, couleur: '#8c86f0' }), m('corbeille', -0.65, -6.8, 0.36, 0.36), m('plante', -0.5, -5.25, 0.55, 0.55),
  // Iris : un atelier
  m('bureau', 3.15, -6.9, 2.1, 0.85, { qui: 'iris' }), m('chaise', 3.15, -7.72, 0.5, 0.5, { qui: 'iris' }),
  m('chevalet', 0.95, -8.55, 0.95, 0.7), m('pots', 2.05, -9.25, 0.6, 0.35), m('pied-photo', 4.7, -8.8, 0.55, 0.55), m('commode', 4.98, -6.85, 0.45, 1.4), m('plante', 4.8, -5.25, 0.5, 0.5),
  // Écho : une régie son
  m('console', 8.3, -6.85, 2.3, 0.9, { qui: 'echo' }), m('chaise', 8.3, -7.7, 0.5, 0.5, { qui: 'echo' }),
  m('enceinte', 6.7, -9.2, 0.6, 0.5), m('enceinte', 9.9, -9.2, 0.6, 0.5), m('vumetre', 8.3, -9.45, 2, 0.14), m('micro', 5.95, -7.15, 0.3, 0.3), m('guitare', 10.2, -7.3, 0.45, 0.6), m('plante', 10.1, -5.25, 0.55, 0.55),
  // Atlas : le bureau du directeur
  m('bureau', -8.1, -0.45, 2.4, 0.95, { qui: 'atlas' }), m('chaise', -8.1, -1.35, 0.55, 0.55, { qui: 'atlas' }),
  m('cible', -9.6, -2.72, 1.5, 0.35), m('globe', -5.65, -2.45, 0.75, 0.75), m('bibliotheque-basse', -10.28, -0.2, 0.42, 2), m('plante', -5.5, 1.35, 0.5, 0.5),
  // Cut : une salle de montage
  m('bureau', 8.1, -0.5, 2.3, 0.85, { qui: 'cut' }), m('chaise', 8.1, -1.33, 0.5, 0.5, { qui: 'cut' }),
  m('montage', 8.1, -2.75, 3, 0.35), m('clap', 5.75, -2.65, 0.7, 0.4), m('plante', 10.1, 1.3, 0.6, 0.6), m('bobines', 10.2, -1.1, 0.45, 0.8),
  // Carl : la base de lancement
  m('bureau', -7.5, 7.35, 2.2, 0.85, { qui: 'carl' }), m('chaise', -7.5, 6.52, 0.5, 0.5, { qui: 'carl' }),
  m('fusee', -9.45, 4.6, 1.5, 1.5), m('calendrier', -6.75, 3.75, 1.6, 0.35), m('colis', -10.05, 7.5, 0.7, 1.3), m('plante', -5.55, 8.85, 0.6, 0.6),
  // Viral : un plateau de tournage
  m('bureau', 7.6, 7.35, 2.2, 0.85, { qui: 'viral' }), m('chaise', 7.6, 6.52, 0.5, 0.5, { qui: 'viral' }),
  m('decor', 9.35, 3.75, 1.9, 0.4), m('anneau', 9.35, 5.75, 0.6, 0.5), m('courbe', 6.5, 3.75, 1.5, 0.35), m('plante', 10.05, 8.85, 0.6, 0.6),
  // Salle de réunion
  m('table', 0, 6.95, 4.2, 1.7), m('ecran', -1.55, 3.8, 2.7, 0.35), m('plante', -3, 8.95, 0.55, 0.55), m('plante', 3, 8.95, 0.55, 0.55),
  // Espace détente
  m('comptoir', -2.5, -2.7, 1.7, 0.6), m('canape', 1.2, -2.6, 2.1, 0.8), m('table-basse', 1.2, -1.25, 0.9, 0.9), m('fauteuil', 2.95, -1.5, 0.85, 0.85, { ry: -P / 2, couleur: '#ffcf5c' }),
  m('babyfoot', -1.5, 0.5, 1.35, 0.75), m('grande-plante', 3.05, 1.3, 0.75, 0.75), m('plante', -3.15, -0.9, 0.5, 0.5),
];

/* Les places. « a » est l'angle du regard : 0 vers la caméra, PI/2 vers la droite. */
export const SIEGES = {
  vigie: { x: -8.35, z: -7.66, a: 0 }, plume: { x: -2.2, z: -7.68, a: 0 }, iris: { x: 3.15, z: -7.66, a: 0 }, echo: { x: 8.3, z: -7.63, a: 0 },
  atlas: { x: -8.1, z: -1.27, a: 0 }, cut: { x: 8.1, z: -1.26, a: 0 }, carl: { x: -7.5, z: 6.58, a: 0 }, viral: { x: 7.6, z: 6.58, a: 0 },
};
/* Le deuxième poste de chacun, où il travaille debout. */
export const OUTILS = {
  vigie: { x: -6.65, z: -8.05, a: 2.4, geste: 'observe' }, plume: { x: -3.7, z: -8.75, a: P, geste: 'epingle' }, iris: { x: 1.6, z: -7.85, a: -2.45, geste: 'peint' }, echo: { x: 5.95, z: -7.7, a: 0, geste: 'chante' },
  atlas: { x: -8.6, z: -2.15, a: -2.1, geste: 'pointe' }, cut: { x: 7.15, z: -2.1, a: 2.7, geste: 'pointe' }, carl: { x: -8.2, z: 5.3, a: -2.1, geste: 'verifie' }, viral: { x: 9.35, z: 4.75, a: 0, geste: 'pose' },
};
/* Où se tient un visiteur : au coin du bureau, côté porte, pour ne cacher le visage de personne. */
export const VISITES = {
  vigie: { x: -7.15, z: -6.0, a: -2.5 }, plume: { x: -3.4, z: -5.95, a: 2.5 }, iris: { x: 1.95, z: -6.0, a: 2.5 }, echo: { x: 7.0, z: -5.9, a: 2.5 },
  atlas: { x: -6.8, z: 0.5, a: -2.5 }, cut: { x: 6.85, z: 0.4, a: 2.5 }, carl: { x: -6.25, z: 8.25, a: -2.5 }, viral: { x: 6.35, z: 8.25, a: 2.5 },
};
/* Devant la porte de chacun, côté couloir. */
export const SEUILS = {
  vigie: { x: -6.3, z: -3.95 }, plume: { x: -4.3, z: -3.95 }, iris: { x: 1, z: -3.95 }, echo: { x: 6.3, z: -3.95 }, atlas: { x: -4.25, z: 0.3 }, cut: { x: 4.25, z: 0.3 }, carl: { x: -4.25, z: 4.5 }, viral: { x: 4.25, z: 4.5 },
};
/* L'ordre autour de la table, de gauche à droite vu de la caméra. L'actionnaire est au centre. */
export const TABLEE = ['vigie', 'plume', 'iris', 'atlas', 'vous', 'echo', 'cut', 'viral', 'carl'];
const autour = [[-2.5, 7.4, P / 2], [-2.5, 6.5, P / 2], [-1.66, 5.6, 0], [-0.83, 5.6, 0], [0, 5.6, 0], [0.83, 5.6, 0], [1.66, 5.6, 0], [2.5, 6.5, -P / 2], [2.5, 7.4, -P / 2]];
export const REUNION = Object.fromEntries(TABLEE.map((i, n) => [i, { x: autour[n][0], z: autour[n][1], a: autour[n][2] }]));
for (const i of TABLEE) MEUBLES.push(m('siege', REUNION[i].x, REUNION[i].z, 0.46, 0.46, { qui: i, ry: REUNION[i].a }));

export const LOISIRS = [
  { nom: 'cafe', places: [{ x: -2.9, z: -2.05, a: P }, { x: -2.15, z: -2.05, a: P }] },
  { nom: 'canape', places: [{ x: 0.72, z: -2.5, a: 0, assis: 1 }, { x: 1.68, z: -2.5, a: 0, assis: 1 }] },
  { nom: 'fauteuil', places: [{ x: 2.88, z: -1.5, a: -P / 2, assis: 1 }] },
  { nom: 'babyfoot', places: [{ x: -1.5, z: -0.15, a: 0 }, { x: -1.5, z: 1.15, a: P }], ensemble: true },
  { nom: 'arrose', places: [{ x: 2.35, z: 1.3, a: P / 2 }] },
  { nom: 'arrose', places: [{ x: -2.6, z: -0.95, a: -P / 2 }] },
  { nom: 'bavarde', places: [{ x: 0.35, z: 0.75, a: P / 2 }, { x: 1.15, z: 0.75, a: -P / 2 }], ensemble: true },
  { nom: 'bavarde', places: [{ x: -4.6, z: -2.2, a: P / 2 }, { x: -3.8, z: -2.2, a: -P / 2 }], ensemble: true },
  { nom: 'bavarde', places: [{ x: 3, z: -3.9, a: P / 2 }, { x: 3.8, z: -3.9, a: -P / 2 }], ensemble: true },
  { nom: 'pause', places: [{ x: 0, z: -0.35, a: 0.2 }] },
  { nom: 'pause', places: [{ x: 4.25, z: 2.4, a: -0.4 }] },
  { nom: 'pause', places: [{ x: -4.25, z: 2.4, a: 0.3 }] },
];
export const ENTREE = { dehors: { x: 4.25, z: 10.9 }, dedans: { x: 0.75, z: 2.45 } };

export const dansPiece = (x, z) => Object.keys(PIECES).find(i => { const p = PIECES[i]; return x > p.x0 && x < p.x1 && z > p.z0 && z < p.z1; });

/* ---------- Se déplacer ---------- */
const PAS = 0.2, RAYON = 0.21;
export class Grille {
  constructor(meubles = MEUBLES, murs = MURS) {
    this.x0 = BORDS.x0 - 1; this.z0 = BORDS.z0; this.l = Math.ceil((BORDS.x1 + 1 - this.x0) / PAS); this.p = Math.ceil((BORDS.z1 + 2.4 - this.z0) / PAS);
    this.plein = new Uint8Array(this.l * this.p);
    const blocs = [
      ...meubles.map(o => [o.x - o.l / 2, o.z - o.p / 2, o.x + o.l / 2, o.z + o.p / 2]),
      ...murs.map(w => w.sens === 'h' ? [w.x0, w.z - EPAIS / 2, w.x1, w.z + EPAIS / 2] : [w.x - EPAIS / 2, w.z0, w.x + EPAIS / 2, w.z1]),
    ];
    for (let j = 0; j < this.p; j++) for (let i = 0; i < this.l; i++) {
      const x = this.x0 + (i + 0.5) * PAS, z = this.z0 + (j + 0.5) * PAS;
      const dehors = (x < BORDS.x0 || x > BORDS.x1 || z > BORDS.z1) && !(z > BORDS.z1 && Math.abs(x - 4.25) < 0.8);
      if (dehors || blocs.some(b => { const dx = Math.max(b[0] - x, 0, x - b[2]), dz = Math.max(b[1] - z, 0, z - b[3]); return dx * dx + dz * dz < RAYON * RAYON; })) this.plein[j * this.l + i] = 1;
    }
    this.boucherRecoins(ENTREE.dedans.x, ENTREE.dedans.z);
  }
  /* Un recoin où personne ne peut aller n'est pas une place libre. */
  boucherRecoins(x, z) {
    const vu = new Uint8Array(this.plein.length), file = [this.case(x, z)];
    vu[file[0]] = 1;
    while (file.length) { const c = file.pop(); for (const n of [c + 1, c - 1, c + this.l, c - this.l]) if (n >= 0 && n < vu.length && !vu[n] && !this.plein[n]) { vu[n] = 1; file.push(n); } }
    this.plein.forEach((_, c) => { if (!vu[c]) this.plein[c] = 1; });
  }
  case(x, z) { const i = Math.floor((x - this.x0) / PAS), j = Math.floor((z - this.z0) / PAS); return i < 0 || j < 0 || i >= this.l || j >= this.p ? -1 : j * this.l + i; }
  libre(x, z) { const c = this.case(x, z); return c >= 0 && !this.plein[c]; }
  centre(c) { return { x: this.x0 + (c % this.l + 0.5) * PAS, z: this.z0 + (Math.floor(c / this.l) + 0.5) * PAS }; }
  /* La case libre la plus proche d'un point, par exemple à côté d'une chaise. */
  proche(x, z, portee = 1.6) {
    if (this.libre(x, z)) return { x, z };
    let mieux = null, min = portee * portee;
    const ici = dansPiece(x, z);
    const n = Math.ceil(portee / PAS), c = this.case(x, z), ci = c % this.l, cj = Math.floor(c / this.l);
    for (let j = Math.max(0, cj - n); j <= Math.min(this.p - 1, cj + n); j++) for (let i = Math.max(0, ci - n); i <= Math.min(this.l - 1, ci + n); i++) {
      if (this.plein[j * this.l + i]) continue;
      const q = this.centre(j * this.l + i), d = (q.x - x) ** 2 + (q.z - z) ** 2;
      if (d < min && (!ici || ici === 'detente' || dansPiece(q.x, q.z) === ici)) { min = d; mieux = q; }
    }
    return mieux;
  }
  droit(a, b) {
    const d = Math.hypot(b.x - a.x, b.z - a.z), n = Math.ceil(d / (PAS / 2));
    for (let k = 1; k < n; k++) if (!this.libre(a.x + (b.x - a.x) * k / n, a.z + (b.z - a.z) * k / n)) return false;
    return true;
  }
  /* A*, puis on retire les points inutiles. Rend la suite des points à rejoindre, ou null. */
  chemin(de, vers) {
    const a = this.proche(de.x, de.z), b = this.proche(vers.x, vers.z);
    if (!a || !b) return null;
    if (this.droit(a, b)) return [b];
    const depart = this.case(a.x, a.z), but = this.case(b.x, b.z), L = this.l, bx = but % L, bz = Math.floor(but / L);
    const ferme = new Uint8Array(this.plein.length), cout = new Float64Array(this.plein.length).fill(Infinity), vient = new Int32Array(this.plein.length).fill(-1), tas = [[0, depart]];
    cout[depart] = 0;
    const estime = c => { const dx = Math.abs(c % L - bx), dz = Math.abs(Math.floor(c / L) - bz); return Math.max(dx, dz) + 0.414 * Math.min(dx, dz); };
    const pousser = e => { let i = tas.push(e) - 1; while (i) { const p = (i - 1) >> 1; if (tas[p][0] <= tas[i][0]) break; [tas[p], tas[i]] = [tas[i], tas[p]]; i = p; } };
    const tirer = () => { const t = tas[0], d = tas.pop(); if (tas.length) { tas[0] = d; let i = 0; for (;;) { let g = 2 * i + 1; if (g >= tas.length) break; if (g + 1 < tas.length && tas[g + 1][0] < tas[g][0]) g++; if (tas[i][0] <= tas[g][0]) break; [tas[g], tas[i]] = [tas[i], tas[g]]; i = g; } } return t; };
    while (tas.length) {
      const c = tirer()[1];
      if (c === but) break;
      if (ferme[c]) continue; ferme[c] = 1; // chaque case une seule fois : sinon les arrondis la font revenir sans fin
      const ci = c % L;
      for (const [dx, dz] of [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [1, -1], [-1, 1], [-1, -1]]) {
        const i = ci + dx, n = c + dx + dz * L;
        if (i < 0 || i >= L || n < 0 || n >= this.plein.length || this.plein[n] || (dx && dz && (this.plein[c + dx] || this.plein[c + dz * L]))) continue;
        const k = cout[c] + (dx && dz ? 1.414 : 1);
        if (k < cout[n]) { cout[n] = k; vient[n] = c; pousser([k + estime(n), n]); }
      }
    }
    if (vient[but] < 0) return null;
    const points = [b];
    for (let c = vient[but]; c >= 0 && c !== depart; c = vient[c]) points.push(this.centre(c));
    points.push(a); points.reverse();
    const net = [];
    for (let i = 0; i < points.length - 1;) { let j = points.length - 1; while (j > i + 1 && !this.droit(points[i], points[j])) j--; net.push(points[j]); i = j; }
    return net;
  }
}
export const longueur = (de, chemin) => chemin.reduce(([s, p], q) => [s + Math.hypot(q.x - p.x, q.z - p.z), q], [0, de])[0];
