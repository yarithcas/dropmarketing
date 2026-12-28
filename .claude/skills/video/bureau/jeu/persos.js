/* Les personnages : un corps en pâte à modeler sur un squelette de treize os, et leurs gestes. */
import { TENUES } from './equipe.js';

const P = Math.PI, OS = { bassin: 0, torse: 1, tete: 2, brasG: 3, avantG: 4, brasD: 5, avantD: 6, cuisseG: 7, jambeG: 8, cuisseD: 9, jambeD: 10, yeux: 11, bouche: 12 };
/* Position de chaque os debout, et son parent. Le personnage regarde vers +z ; G est sa gauche (+x). */
const REPOS = [[0, 0.46, 0, -1], [0, 0.48, 0, 0], [0, 0.9, 0, 1], [0.2, 0.82, 0, 1], [0.235, 0.655, 0, 3], [-0.2, 0.82, 0, 1], [-0.235, 0.655, 0, 5], [0.09, 0.45, 0, 0], [0.09, 0.25, 0, 7], [-0.09, 0.45, 0, 0], [-0.09, 0.25, 0, 9], [0, 1.18, 0.2, 2], [0, 1.055, 0.22, 2]];
const clair = (THREE, c, f) => '#' + new THREE.Color(c).lerp(new THREE.Color(f > 0 ? '#ffffff' : '#1d1430'), Math.abs(f)).getHexString();

function modeler(THREE, F, a, id) {
  const T = TENUES[id], c = (x, f) => clair(THREE, x, f), membre = (x, y0, y1, r, col) => a.pose(F.gelule(r, Math.max(0.01, y0 - y1 - r)), col, x, (y0 + y1) / 2, 0);
  // Jambes et chaussures
  for (const [s, cu, ja] of [[1, OS.cuisseG, OS.jambeG], [-1, OS.cuisseD, OS.jambeD]]) {
    a.sur(cu); membre(0.09 * s, 0.47, 0.24, 0.078, T.bas);
    a.sur(ja); membre(0.09 * s, 0.26, 0.09, 0.07, T.bas);
    a.pose(F.boite(0.135, 0.095, 0.215, 0.045, 2), T.pied, 0.095 * s, 0.05, 0.035).pose(F.boite(0.14, 0.03, 0.22, 0.014), c(T.pied, id === 'vous' || id === 'atlas' ? 0.15 : -0.35), 0.095 * s, 0.015, 0.035);
  }
  a.sur(OS.bassin).pose(F.boule(0.165), T.bas, 0, 0.47, 0, { sy: 0.72, sz: 0.88 });
  // Torse
  a.sur(OS.torse).pose(F.tour([[0.001, 0.44], [0.13, 0.445], [0.178, 0.49], [0.19, 0.58], [0.182, 0.7], [0.158, 0.81], [0.1, 0.875], [0.001, 0.89]]), T.haut, 0, 0, 0, { sz: 0.84 });
  a.pose(F.cyl(0.062, 0.07, 0.1, 14), T.peau, 0, 0.9, 0);
  // Bras et mains
  const manche = id === 'cut' || id === 'iris' ? 0 : 1;
  for (const [s, br, av] of [[1, OS.brasG, OS.avantG], [-1, OS.brasD, OS.avantD]]) {
    a.sur(br).dans({ x: 0.2 * s, y: 0.82, rz: 0.21 * s }, b => b.pose(F.gelule(0.062, 0.12), T.haut, 0, -0.075, 0));
    a.sur(av).dans({ x: 0.235 * s, y: 0.655, rz: 0.12 * s }, b => b.pose(F.gelule(manche ? 0.055 : 0.047, 0.11), manche ? T.haut : T.peau, 0, -0.075, 0).pose(F.cyl(0.06, 0.06, 0.03, 14), manche ? c(T.haut, -0.18) : T.peau, 0, -0.142, 0).pose(F.boule(0.062, 14), T.peau, 0, -0.185, 0).pose(F.gelule(0.02, 0.03), T.peau, -0.045 * s, -0.17, 0.03, { rz: 0.5 * s }));
  }
  // Tête
  a.sur(OS.tete).pose(F.boule(0.27, 26), T.peau, 0, 1.17, 0, { sx: 1.05, sy: 0.98, sz: 0.97 });
  for (const s of [1, -1]) a.pose(F.boule(0.052, 12), c(T.peau, -0.08), 0.28 * s, 1.15, 0, { sx: 0.6 }).pose(F.boule(0.047, 12), c('#ff6f6f', T.peau === '#8a5433' ? -0.25 : 0.25), 0.168 * s, 1.095, 0.187, { sz: 0.35, sy: 0.65, ry: 0.7 * s }).pose(F.gelule(0.0115, 0.055), id === 'atlas' ? '#a9adc4' : T.poil, 0.098 * s, 1.262, 0.236, { rz: P / 2 - 0.13 * s, rx: -0.2 });
  a.pose(F.boule(0.033, 12), c(T.peau, -0.13), 0, 1.135, 0.262);
  a.sur(OS.yeux);
  for (const s of [1, -1]) a.pose(F.boule(0.035, 14), '#1a1430', 0.098 * s, 1.18, 0.236, { sy: 1.35, sz: 0.55 }).pose(F.boule(0.0125, 8), '#ffffff', 0.098 * s + 0.012, 1.2, 0.254);
  a.sur(OS.bouche).pose(F.calotte(0.05, P / 2, 16), '#7a1f2b', 0, 1.07, 0.238, { rx: P, sy: 0.9, sz: 0.5 }).pose(F.boite(0.07, 0.012, 0.02, 0.005), '#fffdf9', 0, 1.064, 0.25);
  // Ce qui rend chacun reconnaissable
  const t = () => a.sur(OS.tete), chapeau = (r, angle, col, y = 1.17, rx = -0.2, z = -0.012) => a.pose(F.calotte(r, angle), col, 0, y, z, { rx, sx: 1.04 });
  ({
    vigie() {
      t(); chapeau(0.292, 1.5, T.poil, 1.18, -0.36);
      for (const [x, y, z, r] of [[-0.09, 1.415, 0.13, 0.085], [0.03, 1.43, 0.14, 0.095], [0.14, 1.4, 0.11, 0.08], [0.21, 1.33, 0.06, 0.07]]) a.pose(F.boule(r, 12), T.poil, x, y, z);
      for (const s of [1, -1]) a.pose(F.tore(0.071, 0.0125), '#1d2457', 0.1 * s, 1.18, 0.262, { ry: 0.12 * s }).pose(F.gelule(0.009, 0.2, 6), '#1d2457', 0.228 * s, 1.185, 0.125, { rx: P / 2, rz: 0.43 * s });
      a.pose(F.gelule(0.01, 0.03, 6), '#1d2457', 0, 1.19, 0.275, { rz: P / 2 });
      a.sur(OS.torse).pose(F.boite(0.09, 0.075, 0.03, 0.012), '#fffdf9', 0.085, 0.72, 0.142, { rx: -0.1 }).pose(F.tore(0.11, 0.03), '#0a9f8b', 0, 0.86, 0, { rx: P / 2 }).pose(F.cyl(0.03, 0.036, 0.08, 12), '#2b357f', -0.055, 0.7, 0.18, { rx: P / 2 }).pose(F.cyl(0.03, 0.036, 0.08, 12), '#2b357f', 0.0, 0.7, 0.185, { rx: P / 2 });
    },
    plume() {
      t(); chapeau(0.285, 1.55, T.poil, 1.18, -0.42);
      for (const [x, y, z, r] of [[0, 1.45, 0.02, 0.12], [0.13, 1.41, 0.07, 0.11], [-0.14, 1.41, 0.06, 0.11], [0.05, 1.42, 0.16, 0.09], [-0.07, 1.41, 0.17, 0.09], [0.24, 1.31, 0.03, 0.1], [-0.25, 1.31, 0.02, 0.1], [0.28, 1.19, -0.05, 0.09], [-0.29, 1.19, -0.05, 0.09], [0.2, 1.22, -0.18, 0.13], [-0.2, 1.22, -0.18, 0.13], [0, 1.27, -0.23, 0.14], [0.12, 1.08, -0.21, 0.11], [-0.12, 1.08, -0.21, 0.11], [0.09, 1.4, -0.13, 0.12], [-0.09, 1.4, -0.13, 0.12]]) a.pose(F.boule(r, 12), z > 0.1 || x > 0.2 ? '#b64a26' : T.poil, x, y, z);
      a.pose(F.gelule(0.011, 0.17, 8), '#ffcf5c', 0.27, 1.24, 0.09, { rx: 1.25, rz: 0.2 }).pose(F.cyl(0.001, 0.012, 0.035, 8), '#1d2457', 0.272, 1.267, 0.198, { rx: 1.25, rz: 0.2 });
      a.sur(OS.torse).pose(F.tore(0.115, 0.05), '#ffcf5c', 0, 0.87, 0.01, { rx: P / 2 + 0.12, sz: 1.1 }).pose(F.boite(0.085, 0.25, 0.04, 0.018), '#ffcf5c', 0.09, 0.73, 0.155, { rz: 0.1, rx: -0.1 }).pose(F.boite(0.087, 0.03, 0.043, 0.012), '#f1a93b', 0.1, 0.635, 0.166, { rz: 0.1, rx: -0.1 });
    },
    iris() {
      t(); chapeau(0.292, 1.62, T.poil, 1.18, -0.48);
      a.pose(F.boule(0.13, 14), T.poil, 0.15, 1.33, 0.13, { sx: 1.25, sy: 0.6, rz: -0.5 }).pose(F.boule(0.12, 14), T.poil, -0.13, 1.35, 0.13, { sx: 1.25, sy: 0.55, rz: 0.55 });
      a.pose(F.boule(0.125, 16), T.poil, 0, 1.52, -0.06).pose(F.tore(0.09, 0.022), '#f8635a', 0, 1.435, -0.05, { rx: P / 2 });
      a.pose(F.gelule(0.014, 0.3, 8), '#ff9f1a', 0, 1.53, -0.05, { rz: 1.15 }).pose(F.cyl(0.001, 0.016, 0.05, 8), '#ffe3c2', 0.172, 1.453, -0.05, { rz: 1.15 - P });
      for (const s of [1, -1]) a.pose(F.tore(0.032, 0.009), '#ffc93c', 0.292 * s, 1.065, 0.02);
      a.sur(OS.torse).pose(F.boite(0.25, 0.32, 0.035, 0.016), '#fff4e2', 0, 0.62, 0.155).pose(F.boite(0.115, 0.075, 0.02, 0.009), '#ffd9c9', 0, 0.565, 0.176);
      for (const s of [1, -1]) a.pose(F.gelule(0.014, 0.12, 6), '#fff4e2', 0.09 * s, 0.82, 0.12, { rx: -0.7 });
      for (const [x, y, co] of [[0.07, 0.7, '#00bfa6'], [-0.075, 0.66, '#ff9f1a'], [0.05, 0.62, '#8c86f0'], [-0.04, 0.73, '#ffcf5c']]) a.pose(F.boule(0.018, 8), co, x, y, 0.172, { sz: 0.4 });
    },
    echo() {
      t(); chapeau(0.287, 1.42, T.poil, 1.18, -0.3);
      a.pose(F.boule(0.215, 20), T.poil, 0, 1.03, 0.055, { sy: 0.8, sx: 1.06 }).pose(F.boule(0.092, 14), T.peau, 0, 1.062, 0.187, { sx: 1.05, sy: 0.62, sz: 0.7 });
      a.pose(F.tore(0.31, 0.03, P), '#f8635a', 0, 1.18, -0.01);
      for (const s of [1, -1]) a.pose(F.cyl(0.095, 0.095, 0.07, 20), '#f8635a', 0.3 * s, 1.16, 0, { rz: P / 2 }).pose(F.cyl(0.06, 0.06, 0.08, 18), '#fffdf9', 0.305 * s, 1.16, 0, { rz: P / 2 });
      a.sur(OS.torse).pose(F.boite(0.17, 0.02, 0.02, 0.008), '#f8635a', 0, 0.7, 0.158);
      for (const [x, h] of [[-0.075, 0.05], [-0.045, 0.09], [-0.015, 0.14], [0.015, 0.075], [0.045, 0.12], [0.075, 0.05]]) a.pose(F.boite(0.016, h, 0.02, 0.007), '#2f2a55', x, 0.7, 0.158);
    },
    cut() {
      t();
      for (const [x, y, z, r] of [[0.23, 1.19, -0.02, 0.09], [-0.23, 1.19, -0.02, 0.09], [0.16, 1.1, -0.17, 0.12], [-0.16, 1.1, -0.17, 0.12], [0, 1.1, -0.21, 0.13], [0.12, 1.285, 0.19, 0.055], [0.04, 1.3, 0.21, 0.055], [-0.05, 1.295, 0.21, 0.05]]) a.pose(F.boule(r, 12), T.poil, x, y, z);
      a.pose(F.calotte(0.297, 1.42), '#4b6fe0', 0, 1.195, -0.015, { rx: -0.1, sx: 1.04 }).pose(F.boule(0.028, 10), '#ffcf5c', 0, 1.495, -0.045);
      a.pose(F.cyl(0.21, 0.225, 0.026, 26), '#2b46a8', 0, 1.27, 0.235, { rx: 0.2, sz: 0.88, sx: 1.05 }).pose(F.boite(0.1, 0.07, 0.02, 0.009), '#fffdf9', 0, 1.355, 0.26, { rx: -0.42 });
      for (const s of [1, -1]) for (const [x, y] of [[0.14, 1.135], [0.185, 1.12], [0.16, 1.11]]) a.pose(F.boule(0.008, 6), '#c97b52', x * s, y, 0.226 - (x - 0.14) * 0.7);
      a.sur(OS.torse).pose(F.boite(0.2, 0.2, 0.03, 0.013), '#fffdf9', 0, 0.68, 0.148, { rx: -0.05 }).pose(F.boite(0.2, 0.045, 0.034, 0.01), '#1d2457', 0, 0.745, 0.152, { rx: -0.05 });
      for (const x of [-0.07, -0.01, 0.05]) a.pose(F.boite(0.026, 0.05, 0.036, 0.006), '#fffdf9', x, 0.745, 0.153, { rz: 0.45, rx: -0.05 });
    },
    viral() {
      t(); a.pose(F.calotte(0.292, P / 2, 22), T.poil, 0, 1.17, 0.02, { rx: -P / 2, sx: 1.06 });
      for (const s of [1, -1]) a.pose(F.gelule(0.085, 0.3), T.poil, 0.25 * s, 0.985, -0.05, { rz: 0.05 * s });
      a.pose(F.boite(0.44, 0.44, 0.13, 0.06, 2), T.poil, 0, 0.95, -0.165);
      a.pose(F.boule(0.265, 26), T.peau, 0, 1.165, 0.012, { sx: 1.01, sy: 0.97, sz: 0.97 });
      a.pose(F.calotte(0.3, 1.4), '#00bfa6', 0, 1.2, -0.015, { rx: -0.2, sx: 1.04 }).pose(F.tore(0.282, 0.038), '#8ff0e0', 0, 1.245, 0.0, { rx: P / 2 - 0.2, sx: 1.04 }).pose(F.boule(0.062, 12), '#8ff0e0', 0, 1.515, -0.075);
      a.sur(OS.torse).pose(F.tore(0.12, 0.05), c(T.haut, -0.1), 0, 0.86, -0.02, { rx: P / 2 - 0.25 }).pose(F.boite(0.2, 0.09, 0.03, 0.013), c(T.haut, -0.12), 0, 0.56, 0.15);
      for (const s of [1, -1]) a.pose(F.gelule(0.008, 0.11, 6), '#fffdf9', 0.045 * s, 0.76, 0.158, { rx: -0.12 }).pose(F.boule(0.014, 8), '#fffdf9', 0.045 * s, 0.695, 0.166);
    },
    atlas() {
      t(); chapeau(0.289, 1.4, T.poil, 1.18, -0.42);
      a.pose(F.boule(0.12, 14), T.poil, 0.1, 1.39, 0.12, { sx: 1.4, sy: 0.55, rz: -0.2 }).pose(F.boule(0.1, 14), T.poil, -0.11, 1.38, 0.1, { sx: 1.2, sy: 0.55, rz: 0.35 });
      a.pose(F.boule(0.215, 20), T.poil, 0, 1.03, 0.055, { sy: 0.8, sx: 1.05 }).pose(F.boule(0.09, 14), T.peau, 0, 1.066, 0.19, { sx: 1.05, sy: 0.5, sz: 0.65 });
      for (const s of [1, -1]) a.pose(F.gelule(0.026, 0.06, 8), T.poil, 0.042 * s, 1.098, 0.25, { rz: P / 2 + 0.35 * s });
      a.sur(OS.torse).pose(F.boite(0.13, 0.22, 0.03, 0.012), '#fffdf9', 0, 0.755, 0.142, { rx: -0.14 }).pose(F.boite(0.045, 0.2, 0.03, 0.012), '#ff9f1a', 0, 0.73, 0.158, { rx: -0.12 }).pose(F.boite(0.055, 0.04, 0.035, 0.014), '#f0850a', 0, 0.835, 0.135);
      for (const s of [1, -1]) a.pose(F.boite(0.055, 0.24, 0.03, 0.012), '#2b357f', 0.076 * s, 0.745, 0.15, { rz: -0.22 * s, rx: -0.12 });
      a.pose(F.boite(0.05, 0.025, 0.02, 0.008), '#ffcf5c', 0.115, 0.76, 0.15);
    },
    carl() {
      t(); chapeau(0.287, 1.42, T.poil, 1.18, -0.38);
      a.pose(F.boule(0.13, 14), T.poil, 0.03, 1.42, 0.13, { sx: 1.35, sy: 0.7, rx: -0.3 }).pose(F.boule(0.09, 12), T.poil, 0.14, 1.41, 0.1);
      for (const s of [1, -1]) a.pose(F.gelule(0.032, 0.07, 10), T.poil, 0.05 * s, 1.092, 0.262, { rz: P / 2 + 0.3 * s }).pose(F.boule(0.022, 8), T.poil, 0.108 * s, 1.083, 0.238);
      a.pose(F.tore(0.305, 0.017, P), '#1d2457', 0, 1.18, -0.01).pose(F.cyl(0.07, 0.07, 0.055, 18), '#1d2457', 0.295, 1.16, 0, { rz: P / 2 }).pose(F.cyl(0.045, 0.045, 0.065, 16), '#8ff0e0', 0.3, 1.16, 0, { rz: P / 2 }).pose(F.cyl(0.045, 0.045, 0.04, 16), '#1d2457', -0.295, 1.16, 0, { rz: P / 2 });
      a.pose(F.gelule(0.009, 0.17, 6), '#1d2457', 0.245, 1.07, 0.13, { rx: 1.2, ry: -0.4 }).pose(F.boule(0.026, 10), '#1d2457', 0.18, 1.032, 0.232);
      a.sur(OS.torse).pose(F.boite(0.022, 0.36, 0.03, 0.009), '#fffdf9', 0, 0.665, 0.153, { rx: -0.04 }).pose(F.tore(0.108, 0.036), '#fffdf9', 0, 0.862, 0, { rx: P / 2 }).pose(F.tore(0.158, 0.03), '#24804a', 0, 0.475, 0, { rx: P / 2, sz: 1, sy: 0.84 });
      a.pose(F.cyl(0.036, 0.036, 0.02, 16), '#ffcf5c', 0.09, 0.735, 0.147, { rx: P / 2 - 0.1 }).pose(F.cyl(0.001, 0.018, 0.045, 8), '#d92d25', 0.09, 0.737, 0.16, { rx: -0.1 });
      for (const [s, br] of [[1, OS.brasG], [-1, OS.brasD]]) a.sur(br).dans({ x: 0.2 * s, y: 0.82, rz: 0.21 * s }, b => b.pose(F.cyl(0.0645, 0.0645, 0.035, 14), '#fffdf9', 0, -0.075, 0));
    },
    vous() {
      t(); chapeau(0.284, 1.3, T.poil, 1.17, -0.5);
      a.pose(F.cyl(0.36, 0.36, 0.028, 32), '#2a2140', 0, 1.375, -0.02, { rx: -0.07 }).pose(F.cyl(0.235, 0.215, 0.3, 28), '#2a2140', 0, 1.53, -0.03, { rx: -0.07 }).pose(F.cyl(0.222, 0.22, 0.06, 28), '#d92d25', 0, 1.425, -0.023, { rx: -0.07 });
      for (const s of [1, -1]) a.pose(F.gelule(0.024, 0.07, 10), '#2a2140', 0.045 * s, 1.092, 0.258, { rz: P / 2 - 0.25 * s });
      a.sur(OS.torse).pose(F.boite(0.13, 0.22, 0.03, 0.012), '#fffdf9', 0, 0.75, 0.143, { rx: -0.14 }).pose(F.boule(0.024, 10), '#b3201a', 0, 0.845, 0.155);
      for (const s of [1, -1]) a.pose(F.boule(0.05, 12), '#d92d25', 0.056 * s, 0.846, 0.142, { sy: 0.7, sz: 0.5 }).pose(F.boite(0.055, 0.24, 0.03, 0.012), '#43226a', 0.076 * s, 0.735, 0.15, { rz: -0.22 * s, rx: -0.12 });
      for (const y of [0.76, 0.69]) a.pose(F.boule(0.013, 8), '#ffc93c', 0, y, 0.162);
    },
  })[id]();
}

/* Un geste règle les articulations. Bras et jambes pointent vers le bas ; un angle x négatif les lève devant. */
const neutre = () => ({ y: 0, z: 0, bx: 0, t: [0, 0, 0], c: [0, 0, 0], g: [0, 0, 0.1, -0.18], d: [0, 0, -0.1, -0.18], jg: [0, 0.02, 0.02], jd: [0, -0.02, 0.02] });
const sin = Math.sin, abs = Math.abs;
export const GESTES = {
  attend(p, t) { p.t[1] = sin(t * 0.7) * 0.07; p.c[1] = sin(t * 0.45) * 0.25; p.y = sin(t * 2) * 0.004; },
  marche(p, t, v) { const f = t * 8.2 * (0.6 + v * 0.32), s = sin(f), k = Math.min(1, 0.55 + v * 0.3); p.jg = [-s * 0.72 * k, 0.02, Math.max(0, sin(f - 1.9)) * 0.95 * k + 0.08]; p.jd = [s * 0.72 * k, -0.02, Math.max(0, sin(f - 1.9 + P)) * 0.95 * k + 0.08]; p.g = [s * 0.62 * k, 0, 0.13, -0.5]; p.d = [-s * 0.62 * k, 0, -0.13, -0.5]; p.y = abs(Math.cos(f)) * 0.034 - 0.012; p.t = [0.07 * k, s * 0.1, 0]; p.c = [-0.05, -s * 0.07, 0]; },
  porte(p, t, v) { GESTES.marche(p, t, v); p.d = [-0.95, 0.25, -0.05, -0.85]; p.g = [-0.95, -0.25, 0.05, -0.85]; },
  tape(p, t) { const k = sin(t * 0.35) > -0.55; p.g = [-0.62, 0, 0.02, -1.05 - (k ? abs(sin(t * 11)) * 0.16 : 0)]; p.d = [-0.62, 0, -0.02, -1.05 - (k ? abs(sin(t * 11 + 1.7)) * 0.16 : 0)]; p.t[0] = 0.1; p.c = [0.13 + sin(t * 1.3) * 0.03, sin(t * 0.55) * 0.16, 0]; },
  pense(p, t) { p.d = [-1.05, 0.55, -0.1, -2.05]; p.g = [-0.55, -0.35, 0.05, -1.45]; p.c = [-0.12 + sin(t * 0.8) * 0.05, 0.22 + sin(t * 0.5) * 0.15, 0.13]; p.t = [0, 0.08, 0]; },
  ecrit(p, t) { p.d = [-0.68, 0.15 + sin(t * 1.1) * 0.12, -0.02, -1.02 + sin(t * 9) * 0.05]; p.g = [-0.55, -0.35, 0.05, -1.15]; p.t = [0.2, 0, 0]; p.c = [0.24, sin(t * 0.5) * 0.08, 0.04]; },
  mixe(p, t) { p.g = [-0.7 + sin(t * 1.7) * 0.12, 0.3, 0.1, -0.85]; p.d = [-0.7 + sin(t * 1.3 + 2) * 0.12, -0.3, -0.1, -0.85]; p.t = [0.09, sin(t * 0.8) * 0.13, 0]; p.c = [0.05 + abs(sin(t * 3.6)) * 0.1, sin(t * 0.8) * 0.2, sin(t * 1.8) * 0.05]; },
  parle(p, t) { p.g = [-0.55 - abs(sin(t * 1.9)) * 0.5, -0.2, 0.25, -1.15 + sin(t * 3.1) * 0.3]; p.d = [-0.5 - abs(sin(t * 1.4 + 1)) * 0.65, 0.2, -0.25, -1.05 + sin(t * 2.6) * 0.35]; p.c = [sin(t * 4.2) * 0.06, sin(t * 0.9) * 0.16, sin(t * 1.6) * 0.06]; p.t = [0.05, sin(t * 0.9) * 0.1, 0]; },
  ecoute(p, t) { p.g = [-0.5, -0.45, 0.05, -1.2]; p.d = [-0.5, 0.45, -0.05, -1.2]; p.c = [0.03 + Math.max(0, sin(t * 1.1)) ** 6 * 0.22, 0, 0.04]; p.t[0] = 0.04; },
  vote(p, t) { p.d = [-2.75 + sin(t * 2.2) * 0.04, 0, 0.32, -0.12]; p.g = [-0.5, -0.4, 0.05, -1.15]; p.t = [0, 0, 0.06]; p.c = [-0.06, 0, 0.05]; },
  salue(p, t) { p.d = [-2.6, 0, 0.55 + sin(t * 9) * 0.3, -0.35]; p.g = [0, 0, 0.14, -0.3]; p.c = [-0.05, 0, 0.1]; p.y = abs(sin(t * 4.5)) * 0.018; },
  attention(p, t) { const k = sin(t * 0.9) > 0.1; if (k) GESTES.salue(p, t); else { p.g = [0.25, 0, 0.55, -1.55]; p.d = [0.25, 0, -0.55, -1.55]; p.c[1] = sin(t * 0.8) * 0.35; p.t[2] = sin(t * 1.2) * 0.03; } },
  boit(p, t) { const k = Math.max(0, sin(t * 0.85)) ** 3; p.d = [-0.75 - k * 0.75, 0.25, -0.05, -1.3 - k * 0.55]; p.g = [0.1, 0, 0.18, -0.6]; p.c = [-k * 0.2, sin(t * 0.4) * 0.2, 0]; },
  bavarde(p, t) { sin(t * 0.52) > 0 ? GESTES.parle(p, t) : GESTES.ecoute(p, t); },
  rit(p, t) { p.c = [-0.18 + abs(sin(t * 7)) * 0.08, 0, 0.06]; p.t = [-0.05 + abs(sin(t * 7)) * 0.05, 0, 0]; p.g = [-0.6, -0.5, 0.05, -1.6]; p.d = [-0.6, 0.5, -0.05, -1.6]; },
  lit(p, t) { p.g = [-0.85, -0.25, 0.02, -1.1]; p.d = [-0.85, 0.25, -0.02, -1.1]; p.c = [0.3, sin(t * 0.7) * 0.1, 0]; p.t[0] = 0.04; },
  detend(p, t) { p.t[0] = -0.2; p.c = [0.08, sin(t * 0.4) * 0.3, 0]; p.g = [-0.35, 0.3, 0.45, -0.55]; p.d = [-0.35, -0.3, -0.45, -0.55]; },
  joue(p, t) { const f = sin(t * 6.5); p.g = [-0.75 + f * 0.14, 0, 0.18, -0.75]; p.d = [-0.75 - f * 0.14, 0, -0.18, -0.75]; p.t = [0.2, f * 0.12, 0]; p.c = [0.15, sin(t * 3) * 0.2, 0]; p.y = abs(sin(t * 6.5)) * 0.018; p.jg = [-0.1, 0.07, 0.2]; p.jd = [-0.1, -0.07, 0.2]; },
  arrose(p, t) { p.d = [-1.05, 0.1, -0.05, -0.55 + sin(t * 1.5) * 0.08]; p.g = [0, 0, 0.16, -0.4]; p.t = [0.12, 0, 0]; p.c = [0.2, 0.1, 0]; },
  observe(p, t) { p.t = [0.3, sin(t * 0.5) * 0.1, 0]; p.c = [0, sin(t * 0.5) * 0.06, 0.06]; p.d = [-1.35, 0.1, -0.1, -0.75]; p.g = [-1.05, -0.2, 0.1, -1.0]; p.jg = [-0.18, 0.05, 0.25]; },
  epingle(p, t) { const k = sin(t * 0.8); p.d = [-2.2 + k * 0.35, 0.1, -0.1 + sin(t * 0.55) * 0.25, -0.5]; p.g = [-0.7, -0.35, 0.05, -1.3]; p.c = [-0.18, sin(t * 0.55) * 0.25, 0]; },
  peint(p, t) { p.d = [-1.45 + sin(t * 2.1) * 0.3, sin(t * 1.3) * 0.3, -0.05, -0.45]; p.g = [-0.75, -0.1, 0.12, -1.1]; p.c = [0, sin(t * 0.6) * 0.12, sin(t * 0.8) * 0.12]; p.t = [0.05, sin(t * 1.3) * 0.08, 0]; },
  chante(p, t) { p.d = [-0.95, 0.35, -0.08, -1.95]; p.g = [-0.55, 0, 0.2 + sin(t * 1.8) * 0.15, -0.9]; p.c = [-0.1 + sin(t * 1.8) * 0.08, 0, sin(t * 0.9) * 0.1]; p.t = [0, 0, sin(t * 0.9) * 0.05]; p.y = abs(sin(t * 1.8)) * 0.01; },
  pointe(p, t) { const k = sin(t * 0.6); p.d = [-1.75 + k * 0.25, -0.1, -0.12 + sin(t * 0.9) * 0.2, -0.2]; p.g = [0.15, 0, 0.5, -1.5]; p.c = [-0.05, sin(t * 0.9) * 0.18, 0]; p.t[1] = k * 0.1; },
  verifie(p, t) { p.g = [-0.95, -0.2, 0.05, -1.05]; p.d = [-0.85, 0.25, -0.02, -1.2 + (sin(t * 0.7) > 0 ? sin(t * 8) * 0.07 : 0)]; const h = sin(t * 0.7) > 0; p.c = h ? [0.28, 0.1, 0] : [-0.28, sin(t * 1.4) * 0.12, 0]; },
  pose(p, t) { const k = Math.floor(t / 2.2) % 3, r = sin(t * 5.4) * 0.09; if (k === 0) { p.d = [-2.5, 0, 0.5, -0.7]; p.g = [0.25, 0, 0.6, -1.6]; p.t[2] = 0.1 + r; } else if (k === 1) { p.g = [-1.5, 0.3, 0.5, -1.2 + r]; p.d = [-1.5, -0.3, -0.5, -1.2 - r]; p.t[1] = r * 2; } else { p.d = [-0.5, 0, -0.9, -0.3]; p.g = [-2.4, 0, -0.5, -0.6]; p.t[2] = -0.1 - r; } p.y = abs(sin(t * 5.4)) * 0.025; p.c = [0, r, r]; p.jg = [-0.08, 0.1, 0.15]; p.jd = [-0.08, -0.1, 0.15]; },
};
/* Assis : les jambes se plient, le haut du corps garde le geste en cours. */
const asseoir = (p, t) => { p.y = -0.065; p.jg = [-1.5, 0.1, 1.42 + sin(t * 0.9) * 0.06]; p.jd = [-1.5, -0.1, 1.42 - sin(t * 0.7) * 0.05]; };
const OBJETS = { boit: 'tasse', peint: 'pinceau', verifie: 'planchette', vote: 'carton', arrose: 'arrosoir', porte: 'dossier', lit: 'livre', ecrit: 'crayon', epingle: 'fiche' };

function creerObjets(THREE, F, Argile, images) {
  const fait = {};
  const plans = {
    tasse: a => a.pose(F.cyl(0.052, 0.045, 0.1, 18), '#fffdf9', 0, -0.03, 0.05).pose(F.cyl(0.044, 0.044, 0.01, 16), '#6b3d20', 0, 0.019, 0.05).pose(F.tore(0.028, 0.009), '#fffdf9', -0.062, -0.03, 0.05),
    pinceau: a => a.pose(F.gelule(0.011, 0.24, 8), '#e6a566', 0, -0.02, 0.09, { rx: 1.2 }).pose(F.boule(0.022, 10), '#00bfa6', 0, 0.028, 0.215, { sz: 1.5 }),
    crayon: a => a.pose(F.gelule(0.01, 0.17, 8), '#ffcf5c', 0, -0.03, 0.03, { rx: 0.5 }),
    planchette: a => a.pose(F.boite(0.2, 0.27, 0.018, 0.008), '#8a5a33', 0.13, 0.02, 0.1, { rx: -0.9 }).pose(F.boite(0.17, 0.22, 0.02, 0.006), '#fffdf9', 0.13, 0.018, 0.106, { rx: -0.9 }).pose(F.boite(0.07, 0.03, 0.03, 0.01), '#9aa0c4', 0.13, 0.09, 0.055, { rx: -0.9 }),
    dossier: a => a.pose(F.boite(0.3, 0.21, 0.035, 0.012), '#ffcf5c', 0.2, 0.02, 0.09, { rx: -0.35 }).pose(F.boite(0.27, 0.2, 0.02, 0.008), '#fffdf9', 0.2, 0.045, 0.085, { rx: -0.35 }),
    livre: a => a.pose(F.boite(0.13, 0.17, 0.02, 0.008), '#f8635a', 0.05, 0.02, 0.09, { rx: -0.7, ry: 0.35 }).pose(F.boite(0.13, 0.17, 0.02, 0.008), '#f8635a', 0.17, 0.02, 0.09, { rx: -0.7, ry: -0.35 }).pose(F.boite(0.11, 0.15, 0.022, 0.006), '#fffdf9', 0.055, 0.028, 0.094, { rx: -0.7, ry: 0.35 }).pose(F.boite(0.11, 0.15, 0.022, 0.006), '#fffdf9', 0.165, 0.028, 0.094, { rx: -0.7, ry: -0.35 }),
    fiche: a => a.pose(F.boite(0.11, 0.09, 0.008, 0.003), '#ffe27a', 0, -0.09, 0.02, { rx: -0.3 }),
    arrosoir: a => a.pose(F.cyl(0.075, 0.085, 0.13, 18), '#4b6fe0', 0, -0.08, 0.06).pose(F.cyl(0.016, 0.022, 0.19, 10), '#4b6fe0', 0, -0.05, 0.19, { rx: 1.05 }).pose(F.cyl(0.04, 0.02, 0.03, 12), '#8ff0e0', 0, 0.005, 0.275, { rx: 1.05 }).pose(F.tore(0.05, 0.011), '#2b46a8', 0, 0.0, 0.05, { ry: P / 2 }),
    carton: a => a.pose(F.cyl(0.013, 0.013, 0.26, 8), '#c98a4b', 0, -0.14, 0).pose(F.cyl(0.165, 0.165, 0.022, 32), '#fffdf9', 0, -0.38, 0, { rx: P / 2 }),
  };
  const matiere = new THREE.MeshLambertMaterial({ vertexColors: true });
  return nom => { if (!fait[nom]) { const a = new Argile(); plans[nom](a); fait[nom] = a.geometrie(false); } const o = new THREE.Mesh(fait[nom], matiere); o.castShadow = true; return o; };
}

export function creerPersos(THREE, { F, Argile }) {
  const matiere = new THREE.MeshLambertMaterial({ vertexColors: true }), objet = creerObjets(THREE, F, Argile);
  return function creer(id) {
    const a = new Argile(); modeler(THREE, F, a, id);
    const os = REPOS.map(() => new THREE.Bone());
    REPOS.forEach(([x, y, z, parent], i) => { const q = parent < 0 ? [0, 0, 0] : REPOS[parent]; os[i].position.set(x - q[0], y - q[1], z - q[2]); if (parent >= 0) os[parent].add(os[i]); });
    const corps = new THREE.SkinnedMesh(a.geometrie(false, true), matiere);
    corps.add(os[0]); corps.bind(new THREE.Skeleton(os)); corps.castShadow = true; corps.receiveShadow = false; corps.frustumCulled = false;
    const racine = new THREE.Group(); racine.add(corps);
    const main = new THREE.Group(); main.position.set(-0.022, -0.185, 0); os[OS.avantD].add(main);
    const j = neutre(), phase = id.length * 1.7 + id.charCodeAt(0), objets = {};
    let cligne = 1 + (phase % 4), bouche = 0, tenu = null, regard = 0, regardVu = 0;
    /* Un pas d'animation : e = {geste, assis, vitesse, parle, objet, regard}. */
    function animer(dt, t, e) {
      const p = neutre(), k = t + phase; let g = e.vitesse > 0.05 ? (e.objet === 'dossier' ? 'porte' : 'marche') : e.geste || 'attend';
      if (!GESTES[g]) g = 'attend';
      GESTES[g](p, k, e.vitesse || 0);
      if (e.assis && !(e.vitesse > 0.05)) { const y = p.y; asseoir(p, k); if (g === 'rit') p.y += y; }
      p.c[1] += regardVu = regardVu + (Math.max(-1.1, Math.min(1.1, e.regard || 0)) - regardVu) * (1 - Math.exp(-dt * 6));
      const f = dt <= 0 ? 1 : 1 - Math.exp(-dt * (e.vitesse > 0.05 ? 22 : 10));
      j.y += (p.y - j.y) * f;
      for (const m of ['t', 'c', 'g', 'd', 'jg', 'jd']) for (let i = 0; i < p[m].length; i++) j[m][i] += (p[m][i] - j[m][i]) * f;
      os[OS.bassin].position.y = 0.46 + j.y;
      os[OS.torse].rotation.set(j.t[0], j.t[1], j.t[2]); os[OS.tete].rotation.set(j.c[0], j.c[1], j.c[2]);
      os[OS.brasG].rotation.set(j.g[0], j.g[1], j.g[2], 'ZXY'); os[OS.avantG].rotation.x = j.g[3];
      os[OS.brasD].rotation.set(j.d[0], j.d[1], j.d[2], 'ZXY'); os[OS.avantD].rotation.x = j.d[3];
      os[OS.cuisseG].rotation.set(j.jg[0], 0, j.jg[1]); os[OS.jambeG].rotation.x = j.jg[2]; os[OS.cuisseD].rotation.set(j.jd[0], 0, j.jd[1]); os[OS.jambeD].rotation.x = j.jd[2];
      cligne -= dt; if (cligne < 0) cligne = 2 + ((k * 7.3) % 4); os[OS.yeux].scale.y = cligne < 0.13 ? 0.12 : 1;
      const veut = e.parle ? 0.55 + abs(sin(k * 13)) * abs(sin(k * 4.7)) * 1.5 : g === 'rit' ? 1.7 : 0.55; bouche += (veut - bouche) * Math.min(1, dt * 25 || 1); os[OS.bouche].scale.set(e.parle ? 0.92 : 1.1, bouche, 1);
      const o = e.objet || OBJETS[g] || null;
      if (o !== tenu) { if (tenu && objets[tenu]) objets[tenu].visible = false; if (o) { if (!objets[o]) { objets[o] = objet(o); main.add(objets[o]); } objets[o].visible = true; } tenu = o; }
    }
    return { id, racine, corps, main, animer, objets };
  };
}
