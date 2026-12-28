/* Tout ce qui est peint : écrans, tableaux, fenêtres, enseignes, et le sol de l'étage.
   Une seule planche d'images pour tout le décor, dessinée au chargement. */
import { PIECES, MURS, MEUBLES, PORTES } from './plan.js';
import { TENUES, A } from './equipe.js';
import { hasard } from './formes.js';

const NAVY = '#1d2457', CREME = '#fffdf9', PI2 = Math.PI * 2;
const rond = (c, x, y, r, f) => { c.beginPath(); c.arc(x, y, r, 0, PI2); if (f) { c.fillStyle = f; c.fill(); } else c.stroke(); };
const pave = (c, x, y, l, h, r, f) => { c.beginPath(); c.roundRect(x, y, l, h, r); if (f) { c.fillStyle = f; c.fill(); } else c.stroke(); };
const trait = (c, pts, col, e) => { c.strokeStyle = col; c.lineWidth = e; c.lineJoin = c.lineCap = 'round'; c.beginPath(); pts.forEach((p, i) => i ? c.lineTo(...p) : c.moveTo(...p)); c.stroke(); };
const mot = (c, t, x, y, taille, col, gras = 800, align = 'center') => { c.font = `${gras} ${taille}px Inter, system-ui, sans-serif`; c.textAlign = align; c.textBaseline = 'middle'; c.fillStyle = col; c.fillText(t, x, y); };
const coeur = (c, x, y, r, f) => { c.beginPath(); c.moveTo(x, y + r); c.bezierCurveTo(x - r * 1.7, y - r * 0.1, x - r * 0.9, y - r * 1.3, x, y - r * 0.35); c.bezierCurveTo(x + r * 0.9, y - r * 1.3, x + r * 1.7, y - r * 0.1, x, y + r); c.fillStyle = f; c.fill(); };
const lecture = (c, x, y, r, f) => { c.beginPath(); c.moveTo(x - r * 0.6, y - r); c.lineTo(x + r, y); c.lineTo(x - r * 0.6, y + r); c.closePath(); c.fillStyle = f; c.fill(); };
const etoile = (c, x, y, r, f) => { c.beginPath(); for (let i = 0; i < 10; i++) { const a = -Math.PI / 2 + i * Math.PI / 5, k = i % 2 ? r * 0.45 : r; c.lineTo(x + Math.cos(a) * k, y + Math.sin(a) * k); } c.closePath(); c.fillStyle = f; c.fill(); };

function ciel(c, l, h, nuit) {
  const g = c.createLinearGradient(0, 0, 0, h);
  nuit ? (g.addColorStop(0, '#141845'), g.addColorStop(1, '#4a3f8f')) : (g.addColorStop(0, '#7cc4ff'), g.addColorStop(0.65, '#d5eeff'), g.addColorStop(1, '#ffe6bd'));
  c.fillStyle = g; c.fillRect(0, 0, l, h);
}
function ville(c, l, h, nuit, graine) {
  const al = hasard(graine); ciel(c, l, h, nuit);
  if (nuit) { for (let i = 0; i < 26; i++) rond(c, al() * l, al() * h * 0.6, 1 + al() * 1.6, '#fff6d8'); rond(c, l * 0.76, h * 0.25, h * 0.1, '#fff1c9'); rond(c, l * 0.72, h * 0.22, h * 0.09, '#1b1f52'); }
  else { rond(c, l * 0.78, h * 0.26, h * 0.1, '#fff3c4'); for (const [x, y, k] of [[0.2, 0.25, 1], [0.52, 0.18, 0.7]]) { for (const [dx, dy, r] of [[-26, 4, 16], [0, -4, 23], [26, 5, 17]]) rond(c, l * x + dx * k, h * y + dy * k, r * k, '#ffffff'); } }
  for (let rang = 0; rang < 2; rang++) for (let x = -10; x < l;) {
    const b = 34 + al() * 40, t = h * (rang ? 0.24 + al() * 0.24 : 0.4 + al() * 0.26);
    c.fillStyle = nuit ? (rang ? '#10143c' : '#262b6b') : (rang ? '#6f8fd6' : '#a9c4f0'); c.fillRect(x, h - t, b, t);
    for (let i = 7; i < b - 8; i += 13) for (let j = 9; j < t - 6; j += 16) if (al() > (nuit ? 0.45 : 0.3)) { c.fillStyle = nuit ? '#ffd27a' : (rang ? '#a9c1f2' : '#cfe0fb'); c.fillRect(x + i, h - t + j, 6, 8); }
    x += b + (rang ? 5 : 0);
  }
}

const DESSINS = nuit => ({
  montage: [1024, 400, (c, l, h) => {
    c.fillStyle = '#171b45'; c.fillRect(0, 0, l, h); pave(c, 14, 14, 250, 206, 10, '#232963'); pave(c, 760, 14, 250, 206, 10, '#232963');
    const g = c.createLinearGradient(0, 14, 0, 220); g.addColorStop(0, '#ffb35a'); g.addColorStop(1, '#f8635a'); pave(c, 440, 14, 144, 206, 12, g);
    rond(c, 512, 92, 30, '#1d2457'); c.beginPath(); c.moveTo(462, 220); c.quadraticCurveTo(466, 126, 512, 126); c.quadraticCurveTo(558, 126, 562, 220); c.fillStyle = '#1d2457'; c.fill(); pave(c, 462, 172, 100, 13, 6, CREME); pave(c, 480, 191, 64, 11, 5, '#ffcf5c');
    for (let i = 0; i < 6; i++) pave(c, 28 + (i % 3) * 78, 30 + Math.floor(i / 3) * 92, 68, 80, 7, ['#8c86f0', '#00bfa6', '#ff9f1a', '#ff7da3', '#4b6fe0', '#ffcf5c'][i]);
    for (let i = 0; i < 5; i++) { pave(c, 776, 32 + i * 37, 218, 13, 6, '#3a418a'); pave(c, 776, 32 + i * 37, 60 + i * 37 % 140, 13, 6, '#8ff0e0'); }
    for (let i = 0; i < 34; i++) { c.fillStyle = '#5a61b5'; c.fillRect(20 + i * 30, 236, 2, i % 5 ? 7 : 13); }
    const al = hasard(7), P = [['#8c86f0', '#a7a2ff'], ['#ff9f1a', '#ffc069'], ['#00bfa6', '#5fe3cf'], ['#f8635a', '#ff928b']];
    P.forEach(([a, b], j) => { for (let x = 20; x < l - 40;) { const w = Math.min(50 + al() * 130, l - 20 - x); pave(c, x, 258 + j * 34, w - 5, 28, 6, al() > 0.4 ? a : b); if (j === 2) for (let i = 6; i < w - 12; i += 6) { c.fillStyle = '#04554a'; const k = 4 + al() * 17; c.fillRect(x + i, 272 + j * 34 - k / 2, 3, k); } x += w; } });
  }],
  liege: [704, 352, (c, l, h) => {
    const al = hasard(3); c.fillStyle = '#d6a067'; c.fillRect(0, 0, l, h); for (let i = 0; i < 900; i++) { c.fillStyle = al() > 0.5 ? '#c58d53' : '#e4b581'; c.fillRect(al() * l, al() * h, 3, 2); }
    const N = [[40, 36, 130, 84, '#ffe27a', 'ACCROCHE', -0.05], [212, 24, 112, 88, CREME, 'MAIS', 0.04], [372, 44, 118, 84, '#bfe0ff', 'DONC', -0.03], [540, 30, 126, 92, '#ffc9c4', 'SUITE ?', 0.06], [80, 190, 150, 118, CREME, '', 0.04], [292, 186, 128, 120, '#cfceff', 'QUI ?', -0.05], [486, 192, 168, 118, CREME, '', 0.03]];
    N.forEach(([x, y, w, k, col, t, a], i) => { c.save(); c.translate(x + w / 2, y + k / 2); c.rotate(a); c.fillStyle = '#7a4f2455'; c.fillRect(-w / 2 + 5, -k / 2 + 7, w, k); c.fillStyle = col; c.fillRect(-w / 2, -k / 2, w, k); if (t) mot(c, t, 0, 2, 23, NAVY); else if (i === 4) { c.fillStyle = '#11141f'; c.fillRect(-62, -46, 124, 92); rond(c, 26, -12, 20, '#ffcf5c'); c.fillStyle = '#e6d8be'; c.fillRect(-44, -6, 28, 52); } else { c.fillStyle = '#ffb35a'; c.fillRect(-70, -46, 140, 92); rond(c, 0, -8, 16, NAVY); c.beginPath(); c.arc(0, 48, 34, Math.PI, 0); c.fillStyle = NAVY; c.fill(); } c.restore(); });
    trait(c, [[105, 42], [268, 32], [431, 50], [603, 36], [356, 192], [155, 196], [105, 42]], '#d92d25', 4); trait(c, [[356, 192], [570, 198]], '#d92d25', 4);
    for (const [x, y] of [[105, 42], [268, 32], [431, 50], [603, 36], [356, 192], [155, 196], [570, 198]]) rond(c, x, y, 8, '#d92d25');
  }],
  radar: [384, 288, (c, l, h) => { c.fillStyle = '#063f3a'; c.fillRect(0, 0, l, h); const x = l / 2, y = h / 2; c.beginPath(); c.moveTo(x, y); c.arc(x, y, 130, -1.2, -0.3); c.fillStyle = '#00bfa688'; c.fill(); c.strokeStyle = '#2fe0c6'; c.lineWidth = 3; for (const r of [40, 84, 128]) rond(c, x, y, r); trait(c, [[x - 140, y], [x + 140, y]], '#2fe0c6', 2); trait(c, [[x, 6], [x, h - 6]], '#2fe0c6', 2); for (const [a, b, r] of [[70, -60, 9], [-46, 36, 7], [28, 66, 8], [-84, -44, 6]]) rond(c, x + a, y + b, r, '#ffcf5c'); }],
  toile: [320, 400, (c, l, h) => { c.fillStyle = '#ffe9c9'; c.fillRect(0, 0, l, h); const g = c.createLinearGradient(0, 0, 0, h); g.addColorStop(0, '#5a2f86'); g.addColorStop(0.55, '#f8635a'); g.addColorStop(1, '#ffcf5c'); c.fillStyle = g; c.fillRect(16, 16, l - 32, h - 32); rond(c, 160, 170, 62, '#ffe9a8'); c.beginPath(); c.moveTo(16, 300); c.quadraticCurveTo(100, 226, 178, 290); c.quadraticCurveTo(250, 344, 304, 272); c.lineTo(304, 384); c.lineTo(16, 384); c.fillStyle = '#241d3f'; c.fill(); c.fillStyle = '#11132c'; c.fillRect(150, 214, 15, 68); rond(c, 157, 206, 14, '#11132c'); }],
  cible: [512, 384, (c, l, h) => { c.fillStyle = CREME; c.fillRect(0, 0, l, h); mot(c, 'Cap : 90 jours', 30, 42, 34, NAVY, 800, 'left'); for (const [r, f] of [[92, '#d92d25'], [70, CREME], [47, '#d92d25'], [23, CREME], [10, '#d92d25']]) rond(c, 388, 216, r, f); trait(c, [[60, 330], [150, 268], [206, 296], [300, 236], [372, 220]], '#34409c', 9); trait(c, [[344, 200], [374, 219], [350, 246]], '#34409c', 9); for (const [x, y, t] of [[60, 330, '1'], [180, 283, '2'], [300, 236, '3']]) { rond(c, x, y, 23, '#ffcf5c'); mot(c, t, x, y + 1, 26, NAVY); } for (const y of [92, 124]) pave(c, 30, y, y === 92 ? 190 : 140, 13, 6, '#c6cdf3'); }],
  calendrier: [512, 384, (c, l, h) => { c.fillStyle = CREME; c.fillRect(0, 0, l, h); c.fillStyle = '#2f9e5b'; c.fillRect(0, 0, l, 66); mot(c, 'Lancements', l / 2, 35, 34, CREME); const J = 'LMMJVSD'; for (let i = 0; i < 7; i++) mot(c, J[i], 50 + i * 69, 90, 24, '#6b7199'); for (let j = 0; j < 3; j++) for (let i = 0; i < 7; i++) pave(c, 22 + i * 69, 112 + j * 88, 57, 76, 9, (i + j) % 2 ? '#eef0fb' : '#e2e6f8'); for (const [i, j, f] of [[1, 0, '#ff7da3'], [4, 0, '#ff9f1a'], [2, 1, '#8c86f0'], [5, 1, '#ff7da3'], [0, 2, '#00bfa6'], [3, 2, '#ff9f1a']]) { pave(c, 27 + i * 69, 117 + j * 88, 47, 66, 8, f); lecture(c, 50 + i * 69, 150 + j * 88, 13, CREME); } }],
  courbe: [512, 384, (c, l, h) => { c.fillStyle = CREME; c.fillRect(0, 0, l, h); mot(c, 'Rétention', 30, 44, 34, NAVY, 800, 'left'); for (let i = 0; i < 4; i++) trait(c, [[40, 100 + i * 66], [482, 100 + i * 66]], '#e3e5f4', 3); [150, 120, 128, 96, 104, 88].forEach((k, i) => pave(c, 56 + i * 72, 330 - k, 42, k, 8, i % 2 ? '#ffc6d6' : '#ffb0c8')); trait(c, [[52, 112], [118, 150], [190, 162], [262, 214], [334, 206], [410, 232], [474, 222]], '#ff5d8c', 10); rond(c, 262, 214, 15, '#ffcf5c'); c.lineWidth = 5; c.strokeStyle = NAVY; rond(c, 262, 214, 15); }],
  fond: [576, 400, (c, l, h) => { const g = c.createLinearGradient(0, 0, l, h); g.addColorStop(0, '#ff7da3'); g.addColorStop(0.55, '#ff9f6b'); g.addColorStop(1, '#ffcf5c'); c.fillStyle = g; c.fillRect(0, 0, l, h); const al = hasard(5); for (let i = 0; i < 15; i++) { const x = 40 + al() * (l - 80), y = 40 + al() * (h - 80); al() > 0.45 ? coeur(c, x, y, 15 + al() * 17, i % 2 ? '#fffdf9' : '#ffd8e4') : etoile(c, x, y, 16 + al() * 15, i % 2 ? '#fff1b8' : '#fffdf9'); } }],
  fenetreA: [448, 336, (c, l, h) => ville(c, l, h, nuit, 11)], fenetreB: [448, 336, (c, l, h) => ville(c, l, h, nuit, 29)],
  affiche1: [240, 330, (c, l, h) => { c.fillStyle = '#ff9f1a'; c.fillRect(0, 0, l, h); rond(c, 120, 130, 68, '#ffe3a8'); c.fillStyle = NAVY; c.fillRect(88, 96, 64, 150); rond(c, 138, 176, 6, '#ffcf5c'); c.beginPath(); c.moveTo(152, 96); c.lineTo(212, 246); c.lineTo(152, 246); c.fillStyle = '#ffe9a855'; c.fill(); mot(c, 'LA PORTE', 120, 288, 32, NAVY); }],
  affiche2: [240, 330, (c, l, h) => { c.fillStyle = '#241d3f'; c.fillRect(0, 0, l, h); c.beginPath(); c.ellipse(120, 140, 88, 52, 0, 0, PI2); c.fillStyle = CREME; c.fill(); rond(c, 120, 140, 40, '#00bfa6'); rond(c, 120, 140, 19, '#11132c'); rond(c, 134, 126, 8, CREME); mot(c, 'IL SAIT', 120, 278, 38, '#ffcf5c'); }],
  affiche3: [240, 330, (c, l, h) => { c.fillStyle = '#ffcf5c'; c.fillRect(0, 0, l, h); for (const [r, f] of [[82, '#1a1530'], [70, '#2f2a55'], [56, '#1a1530'], [30, '#f8635a'], [7, CREME]]) rond(c, 120, 138, r, f); mot(c, 'SILENCE', 120, 284, 36, '#1a1530'); }],
  affiche4: [240, 330, (c, l, h) => { c.fillStyle = '#8c86f0'; c.fillRect(0, 0, l, h); pave(c, 62, 40, 116, 196, 18, NAVY); pave(c, 72, 58, 96, 158, 8, '#ffc9c4'); lecture(c, 122, 137, 26, CREME); mot(c, '9:16', 120, 284, 44, CREME); }],
  affiche5: [240, 330, (c, l, h) => { c.fillStyle = '#00bfa6'; c.fillRect(0, 0, l, h); const al = hasard(2); for (let i = 0; i < 7; i++) { const y = 62 + i * 27; trait(c, Array.from({ length: 11 }, (_, k) => [28 + k * 18.4, y + Math.sin(k * 0.8 + i) * 9]), i % 2 ? '#8ff0e0' : CREME, 7); } mot(c, 'ÉCOUTE', 120, 288, 38, '#04554a'); }],
  enseigne: [1000, 128, (c, l, h) => { c.fillStyle = CREME; c.fillRect(0, 0, l, h); rond(c, 76, 64, 24, '#f85149'); rond(c, 134, 64, 24, '#fdba74'); rond(c, 192, 64, 24, '#00bfa6'); mot(c, 'Studio vidéo IA', 246, 68, 82, NAVY, 800, 'left'); }],
  telephone: [120, 220, (c, l, h) => { const g = c.createLinearGradient(0, 0, 0, h); g.addColorStop(0, '#8c86f0'); g.addColorStop(1, '#ff7da3'); c.fillStyle = g; c.fillRect(0, 0, l, h); lecture(c, 62, 100, 24, CREME); coeur(c, 98, 128, 10, CREME); pave(c, 12, 176, 70, 9, 4, CREME); pave(c, 12, 192, 48, 9, 4, '#ffffffaa'); }],
  bouton: [128, 128, (c, l, h) => { c.fillStyle = '#d92d25'; c.fillRect(0, 0, l, h); mot(c, 'GO', 64, 68, 56, CREME); }],
  ...Object.fromEntries(['A', 'B', 'C', 'D', 'oui', 'non'].map((t, i) => ['v-' + t, [128, 128, (c, l, h) => { c.fillStyle = ['#4b6fe0', '#ff9f1a', '#00a08b', '#b14fd6', '#2f9e5b', '#d92d25'][i]; c.fillRect(0, 0, l, h); mot(c, t === 'oui' ? 'Oui' : t === 'non' ? 'Non' : t, 64, 69, t.length > 1 ? 50 : 82, CREME); }]])),
  ...Object.fromEntries([...Object.keys(TENUES).filter(i => i !== 'vous').map(i => [i, A[i].nom, TENUES[i].haut]), ['reunion', 'Réunion', '#5b57c9'], ['detente', 'Pause café', '#c9772f']].map(([i, t, col]) => ['n-' + i, [300, 88, (c, l, h) => { c.fillStyle = col; c.fillRect(0, 0, l, h); const k = i === 'echo' ? NAVY : CREME; mot(c, t, l / 2, h / 2 + 3, t.length > 8 ? 46 : 56, k); }]])),
});

export function peindrePlanche(THREE, nuit) {
  const large = 2048, places = []; let x = 0, y = 0, rang = 0;
  for (const [nom, [l, h, peindre]] of Object.entries(DESSINS(nuit)).sort((a, b) => b[1][1] - a[1][1])) {
    if (x + l + 8 > large) { x = 0; y += rang + 8; rang = 0; }
    places.push([nom, x, y, l, h, peindre]); x += l + 8; rang = Math.max(rang, h);
  }
  const toile = document.createElement('canvas'), uv = {}, haut = y + rang + 2; toile.width = large; toile.height = haut;
  const c = toile.getContext('2d');
  for (const [nom, x, y, l, h, peindre] of places) {
    c.save(); c.beginPath(); c.rect(x, y, l, h); c.clip(); c.translate(x, y); peindre(c, l, h); c.restore();
    uv[nom] = [(x + 1) / large, 1 - (y + h - 1) / haut, (x + l - 1) / large, 1 - (y + 1) / haut];
  }
  const t = new THREE.CanvasTexture(toile); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4;
  return { texture: t, uv };
}

/* ---------- Le sol ---------- */
export const DALLE = { x0: -11.3, x1: 11.3, z0: -10.2, z1: 10.1 };
const SOLS = {
  vigie(c, p, T) { c.strokeStyle = '#ffffff30'; c.lineWidth = 0.03; const x = -8.35, z = -5.9; for (const r of [0.5, 1, 1.5]) rond(c, x, z, r); etoile(c, x, z, 0.42, '#ffffff55'); },
  plume(c, p) { parquet(c, p, '#c9824222', 0.32); c.fillStyle = '#8c86f0'; c.beginPath(); c.ellipse(-2.2, -6.35, 1.75, 1.1, 0, 0, PI2); c.fill(); c.strokeStyle = '#c9c5ff'; c.lineWidth = 0.07; c.beginPath(); c.ellipse(-2.2, -6.35, 1.55, 0.93, 0, 0, PI2); c.stroke(); for (const [x, z] of [[-0.95, -6.35], [-0.4, -6.35], [-0.75, -6.1]]) rond(c, x, z, 0.09, '#fff7ea'); },
  iris(c) { const al = hasard(12); for (let i = 0; i < 26; i++) rond(c, 0.4 + al() * 4.5, -9.2 + al() * 4.2, 0.03 + al() * 0.13, ['#ffcf5c', '#00bfa6', '#fffdf9', '#8c86f0', '#ff9f1a'][i % 5]); rond(c, 1.35, -8, 0.95, '#fff0ea'); c.strokeStyle = '#f8635a'; c.lineWidth = 0.05; rond(c, 1.35, -8, 0.85); },
  echo(c) { for (let i = 5; i > 0; i--) rond(c, 8.3, -6.8, 0.38 * i + 0.1, i % 2 ? '#6f6bd6' : '#a5a2f5'); },
  atlas(c, p) { parquet(c, p, '#ffffff1f', 0.4); pave(c, -9.75, -1.95, 3.5, 2.6, 0.18, '#34409c'); c.strokeStyle = '#ffcf5c'; c.lineWidth = 0.055; pave(c, -9.6, -1.8, 3.2, 2.3, 0.12); },
  cut(c, p) { carreaux(c, p, '#ffffff2a', 0.7); c.fillStyle = '#1f3f56'; c.fillRect(5.35, 0.62, 5, 0.72); for (let x = 5.45; x < 10.3; x += 0.26) { c.fillStyle = '#e9fff9'; c.fillRect(x, 0.68, 0.13, 0.09); c.fillRect(x, 1.19, 0.13, 0.09); } for (let x = 5.5; x < 10; x += 0.97) pave(c, x, 0.83, 0.86, 0.3, 0.05, ['#ff9f1a', '#ffcf5c', '#ff7da3', '#8c86f0', '#8ff0e0'][Math.round((x - 5.5) / 0.97)]); },
  carl(c) { rond(c, -9.45, 4.6, 1.06, '#4a5260'); c.lineWidth = 0.17; for (let i = 0; i < 24; i++) { c.strokeStyle = i % 2 ? '#ffcf5c' : '#1d2457'; c.beginPath(); c.arc(-9.45, 4.6, 0.96, i * PI2 / 24, (i + 1) * PI2 / 24); c.stroke(); } [['3', -8.05], ['2', -7.5], ['1', -6.95]].forEach(([t, x]) => { c.save(); c.translate(x, 5.65); c.scale(0.01, 0.01); mot(c, t, 0, 0, 58, '#ffffff8c'); c.restore(); }); for (let i = 0; i < 6; i++) { c.fillStyle = '#ffffff55'; c.fillRect(-9.45 + 1.2 + i * 0.32, 4.56, 0.17, 0.07); } },
  viral(c) { rond(c, 9.35, 5, 1.02, '#ff7da3'); rond(c, 9.35, 5, 0.86, '#ffd0de'); c.save(); c.translate(9.35, 5.05); c.scale(0.01, 0.01); coeur(c, 0, 0, 46, '#ff7da3'); c.restore(); for (const [x, z] of [[8.6, 6.3], [6.2, 5.4], [5.7, 8.7]]) { c.save(); c.translate(x, z); c.scale(0.01, 0.01); etoile(c, 0, 0, 24, '#ffffff66'); c.restore(); } },
  reunion(c) { pave(c, -3.05, 5.05, 6.1, 3.7, 0.9, '#7b77dd'); c.strokeStyle = '#d5d3ff'; c.lineWidth = 0.07; pave(c, -2.85, 5.25, 5.7, 3.3, 0.8); },
  detente(c, p) { parquet(c, p, '#b8743218', 0.36); rond(c, 1.2, -1.3, 1.42, '#ff9f1a'); rond(c, 1.2, -1.3, 1.22, '#ffd08a'); rond(c, 1.2, -1.3, 0.8, '#ffe4b8'); pave(c, -2.5, -0.35, 2, 1.7, 0.14, '#5fbfae'); c.strokeStyle = '#d9fff6'; c.lineWidth = 0.05; pave(c, -2.38, -0.23, 1.76, 1.46, 0.1); },
};
function parquet(c, p, col, pas) { const al = hasard(8); c.fillStyle = col; let k = 0; for (let z = p.z0; z < p.z1; z += pas, k++) { if (k % 2) c.fillRect(p.x0, z, p.x1 - p.x0, pas); for (let x = p.x0 + al() * 1.6; x < p.x1; x += 1.3 + al()) c.fillRect(x, z, 0.022, pas); } }
function carreaux(c, p, col, pas) { c.fillStyle = col; for (let x = p.x0; x < p.x1; x += pas) c.fillRect(x, p.z0, 0.025, p.z1 - p.z0); for (let z = p.z0; z < p.z1; z += pas) c.fillRect(p.x0, z, p.x1 - p.x0, 0.025); }

export function peindreSol(THREE, nuit, px) {
  const { x0, x1, z0, z1 } = DALLE, toile = document.createElement('canvas'); toile.width = Math.round((x1 - x0) * px); toile.height = Math.round((z1 - z0) * px);
  const c = toile.getContext('2d'); c.scale(px, px); c.translate(-x0, -z0);
  c.fillStyle = '#f6e3c5'; c.fillRect(x0, z0, x1 - x0, z1 - z0);
  carreaux(c, { x0: -10.6, x1: 10.6, z0: -4.7, z1: 9.4 }, '#e6cda6', 0.94);
  for (const [i, p] of Object.entries(PIECES)) {
    c.save(); c.beginPath(); c.rect(p.x0, p.z0, p.x1 - p.x0, p.z1 - p.z0); if (i !== 'detente') c.clip();
    c.fillStyle = i === 'reunion' ? '#a3a0f0' : i === 'detente' ? '#efc48e' : TENUES[i].sol; i === 'detente' ? (pave(c, p.x0, p.z0, p.x1 - p.x0, p.z1 - p.z0, 0.5, '#efc48e'), c.clip()) : c.fillRect(p.x0, p.z0, p.x1 - p.x0, p.z1 - p.z0);
    SOLS[i](c, p, TENUES[i]); c.restore();
  }
  // Paillassons devant les portes
  for (const d of PORTES) { const large = d.large || 1.2, col = d.de === 'reunion' ? '#5b57c9' : d.de === 'entree' ? '#d92d25' : TENUES[d.de].haut; c.save(); c.translate(d.x, d.z); if (d.sens === 'v') c.rotate(Math.PI / 2); pave(c, -large / 2 + 0.1, -0.34, large - 0.2, 0.68, 0.09, col); c.fillStyle = '#ffffff3d'; c.fillRect(-large / 2 + 0.2, -0.24, large - 0.4, 0.045); c.fillRect(-large / 2 + 0.2, 0.195, large - 0.4, 0.045); c.restore(); }
  // Ombres douces au pied des murs et des meubles
  const ombre = (x, z, l, p, flou, a) => { c.save(); c.shadowColor = `rgba(29,20,60,${a})`; c.shadowBlur = flou * px; c.shadowOffsetX = 4000 * 4; c.fillStyle = '#000'; c.setTransform(px, 0, 0, px, -x0 * px - 16000, -z0 * px); c.fillRect(x, z, l, p); c.restore(); };
  for (const w of MURS) w.sens === 'h' ? ombre(w.x0 - 0.05, w.z - 0.16, w.x1 - w.x0 + 0.1, 0.32, 0.4, w.genre === 'verre' ? 0.2 : 0.42) : ombre(w.x - 0.16, w.z0 - 0.05, 0.32, w.z1 - w.z0 + 0.1, 0.4, w.genre === 'verre' ? 0.2 : 0.42);
  for (const m of MEUBLES) { const k = m.type === 'siege' || m.type === 'chaise' ? 0.05 : 0; ombre(m.x - m.l / 2 + k, m.z - m.p / 2 + k, m.l - 2 * k, m.p - 2 * k, 0.26, 0.5); }
  if (nuit) { // La nuit, chaque pièce garde sa lumière et les couloirs s'éteignent
    c.globalCompositeOperation = 'multiply'; c.fillStyle = '#8f8fd6'; c.fillRect(x0, z0, x1 - x0, z1 - z0);
    for (const p of Object.values(PIECES)) { const l = p.x1 - p.x0, h = p.z1 - p.z0, x = p.x0 + l / 2, z = p.z0 + h / 2, g = c.createRadialGradient(x, z, 0.4, x, z, Math.hypot(l, h) * 0.52); for (const [q, col] of [[0, '#fff6e2'], [0.45, '#f6dcc0'], [0.8, '#c9a9b4'], [1, '#a08fc0']]) g.addColorStop(q, col); c.globalCompositeOperation = 'source-over'; c.save(); c.beginPath(); c.rect(p.x0, p.z0, l, h); c.clip(); c.globalCompositeOperation = 'color-dodge'; c.fillStyle = '#707029'; c.fillRect(p.x0, p.z0, l, h); c.globalCompositeOperation = 'multiply'; c.fillStyle = g; c.fillRect(p.x0, p.z0, l, h); c.restore(); }
    c.globalCompositeOperation = 'source-over';
  }
  const t = new THREE.CanvasTexture(toile); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
  return t;
}

/* L'écran de la salle de réunion, repeint à chaque étape. */
export function creerEcran(THREE) {
  const toile = document.createElement('canvas'); toile.width = 864; toile.height = 480;
  const c = toile.getContext('2d'), t = new THREE.CanvasTexture(toile); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4;
  const lignes = (texte, large, taille, max) => { c.font = `700 ${taille}px Inter, system-ui, sans-serif`; const L = ['']; for (const m of String(texte).split(/\s+/)) { const e = (L.at(-1) + ' ' + m).trim(); if (c.measureText(e).width > large && L.at(-1)) L.push(m); else L[L.length - 1] = e; } if (L.length > max) { L.length = max; L[max - 1] = L[max - 1].replace(/.{2}$/, '') + '…'; } return L; };
  const COL = { A: '#4b6fe0', B: '#ff9f1a', C: '#00a08b', D: '#b14fd6' };
  return { texture: t, peindre({ titre = 'Salle de réunion', sujet = '', propositions = [], votes = {}, choix = null } = {}) {
    c.fillStyle = '#171b45'; c.fillRect(0, 0, 864, 480); mot(c, titre, 34, 46, 30, '#8ff0e0', 800, 'left');
    if (!propositions.length) { const L = lignes(sujet || 'Prête pour la prochaine réunion', 790, 54, 4); L.forEach((l, i) => mot(c, l, 34, 270 + (i - (L.length - 1) / 2) * 66, 54, CREME, 700, 'left')); }
    else {
      lignes(sujet, 790, 28, 1).forEach(l => mot(c, l, 34, 92, 28, '#c3c5ea', 700, 'left'));
      const n = propositions.length, k = 350 / n, total = Math.max(1, Object.values(votes).reduce((a, b) => a + b, 0));
      propositions.forEach((p, i) => { const y = 122 + i * k, h = k - 14, v = votes[p.lettre] || 0; pave(c, 30, y, 804, h, 16, choix === p.lettre ? '#34409c' : '#232963'); if (v) pave(c, 30, y, Math.max(40, 804 * v / total), h, 16, COL[p.lettre] + '66'); rond(c, 30 + 46, y + h / 2, Math.min(32, h * 0.4), COL[p.lettre]); mot(c, p.lettre, 76, y + h / 2 + 2, Math.min(38, h * 0.5), CREME); const L = lignes(p.titre, v || choix ? 560 : 660, Math.min(32, h * 0.38), h > 84 ? 2 : 1); L.forEach((l, j) => mot(c, l, 128, y + h / 2 + (j - (L.length - 1) / 2) * 36 + 2, Math.min(32, h * 0.38), CREME, 700, 'left')); if (v || choix) mot(c, `${v} voix`, 806, y + h / 2 + 2, 32, CREME, 800, 'right'); });
    }
    t.needsUpdate = true;
  } };
}
