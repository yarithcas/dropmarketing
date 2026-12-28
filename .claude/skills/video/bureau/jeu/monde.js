/* Le monde en 3D : lumière, caméra, commandes, étiquettes. Il montre ce que « vie » décide. */
import { creerFormes } from './formes.js';
import { creerPersos } from './persos.js';
import { creerDecor } from './decor.js';
import { PIECES } from './plan.js';
import { TOUS, TENUES, nom } from './equipe.js';

const P = Math.PI, RAD = P / 180, borne = (x, a, b) => Math.max(a, Math.min(b, x)), doux = x => { x = borne(x, 0, 1); return x * x * (3 - 2 * x); };
const ETATS = { travail: '#00bfa6', attente: '#e5342b' };

export function creerMonde(THREE, { toile, calque, vie, nuit = false, calme = false, marges = () => ({}), surAgent = () => {}, surSol = () => {}, surPanne = () => {} }) {
  const tactile = matchMedia('(pointer: coarse)').matches, petit = tactile || Math.min(innerWidth, innerHeight) < 560;
  const rendu = new THREE.WebGLRenderer({ canvas: toile, antialias: true, alpha: true, powerPreference: 'high-performance' });
  rendu.shadowMap.enabled = true; rendu.shadowMap.type = THREE.PCFSoftShadowMap;
  const scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(28, 1, 1, 160), FOV = 28 * RAD;
  scene.add(new THREE.HemisphereLight(nuit ? '#b9bdff' : '#eef3ff', nuit ? '#b87a6e' : '#eeb27c', nuit ? 1.75 : 1.95));
  const soleil = new THREE.DirectionalLight(nuit ? '#aab6ff' : '#fff0d2', nuit ? 0.95 : 2.35); soleil.position.set(9, 20, 13); soleil.castShadow = true;
  soleil.shadow.mapSize.setScalar(2048); soleil.shadow.normalBias = 0.03; soleil.shadow.bias = -0.0004; Object.assign(soleil.shadow.camera, { left: -17, right: 17, top: 15, bottom: -15, near: 1, far: 60 }); scene.add(soleil);
  const outils = creerFormes(THREE), decor = creerDecor(THREE, outils, { nuit, px: petit ? 88 : 140 }); scene.add(decor.groupe);

  /* ---------- Les personnages ---------- */
  const creer = creerPersos(THREE, outils), persos = {}, tmp = new THREE.Vector3(), O = '#1d143c';
  const tache = document.createElement('canvas'); tache.width = tache.height = 64; { const c = tache.getContext('2d'), g = c.createRadialGradient(32, 32, 4, 32, 32, 31); g.addColorStop(0, '#000000'); g.addColorStop(0.45, '#00000099'); g.addColorStop(1, '#00000000'); c.fillStyle = g; c.fillRect(0, 0, 64, 64); }
  const ombreTex = new THREE.CanvasTexture(tache), plat = new THREE.PlaneGeometry(1, 1).rotateX(-P / 2), couronne = new THREE.RingGeometry(0.36, 0.44, 40).rotateX(-P / 2), matCarton = new THREE.MeshBasicMaterial({ map: decor.planche.texture });
  for (const id of TOUS) {
    const o = creer(id), ombre = new THREE.Mesh(plat, new THREE.MeshBasicMaterial({ map: ombreTex, color: O, transparent: true, opacity: 0.42, depthWrite: false })), anneau = new THREE.Mesh(couronne, new THREE.MeshBasicMaterial({ color: '#ffffff', transparent: true, opacity: 0, depthWrite: false }));
    ombre.scale.set(0.78, 1, 0.66); ombre.position.y = 0.012; anneau.position.y = 0.016; ombre.renderOrder = anneau.renderOrder = 1; o.racine.add(ombre, anneau); scene.add(o.racine);
    const lettre = new THREE.Mesh(new THREE.CircleGeometry(0.146, 28), matCarton); lettre.rotation.x = P; lettre.position.set(0, -0.38, -0.0125);
    persos[id] = Object.assign(o, { ombre, anneau, lettre, montre: null });
  }
  const poserLettre = (o, l) => { if (o.montre === l) return; o.montre = l; const [u0, v0, u1, v1] = decor.images['v-' + l] || decor.images['v-A'], uv = o.lettre.geometry.attributes.uv, q = o.lettre.geometry.attributes.position; for (let i = 0; i < uv.count; i++) uv.setXY(i, u0 + (u1 - u0) * (q.getX(i) / 0.292 + 0.5), v0 + (v1 - v0) * (q.getY(i) / 0.292 + 0.5)); uv.needsUpdate = true; };

  /* ---------- Les étiquettes au-dessus des têtes ---------- */
  const tags = {};
  if (calque) for (const id of TOUS) {
    const e = document.createElement('div'); e.className = 'tag'; e.setAttribute('aria-hidden', 'true');
    e.innerHTML = '<p class="bulle"></p><span class="nom"><i></i><b></b></span>'; e.querySelector('b').textContent = id === 'vous' ? 'Toi' : nom(id); calque.append(e);
    tags[id] = { e, bulle: e.firstChild, texte: '', etat: '', x: 0, y: 0, h: 0 };
  }

  /* ---------- La caméra ---------- */
  const vue = { x: 0, z: 0, d: 60, yaw: 0, ox: 0, oy: 0 }, but = { x: 0, z: 0, d: 43, yaw: 0 }; let mode = 'ensemble', suivi = null, W = 1, H = 1, loin = 43, choisi = null;
  const pente = d => (36 + 15 * doux((d - 10) / 20)) * RAD;
  const placer = v => { const b = pente(v.d), h = v.regardY ?? 0.5; cam.position.set(v.x + Math.sin(v.yaw) * Math.cos(b) * v.d, h + Math.sin(b) * v.d, v.z + Math.cos(v.yaw) * Math.cos(b) * v.d); cam.lookAt(v.x, h, v.z); cam.updateMatrixWorld(); };
  const lireMarges = () => { const m = marges() || {}; return { haut: m.haut || 0, bas: m.bas || 0, gauche: m.gauche || 0, droite: m.droite || 0 }; };
  const decaler = (ox, oy) => { cam.setViewOffset(W, H, ox, oy, W, H); };
  /* Trouve la caméra qui fait tenir des points dans la partie libre de l'écran. */
  function cadrer(points, yaw = 0, air = 1.03) {
    const m = lireMarges(), l = Math.max(80, W - m.gauche - m.droite), h = Math.max(80, H - m.haut - m.bas), v = { x: 0, z: 0, d: 30, yaw };
    decaler((m.droite - m.gauche) / 2, (m.bas - m.haut) / 2);
    for (let n = 0; n < 24; n++) {
      placer(v); let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9;
      for (const p of points) { tmp.set(p[0], p[1], p[2]).project(cam); const x = (tmp.x + 1) / 2 * W, y = (1 - tmp.y) / 2 * H; x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); }
      const s = H / (2 * Math.tan(FOV / 2) * v.d), dx = ((x0 + x1) / 2 - (m.gauche + l / 2)) / s, dz = ((y0 + y1) / 2 - (m.haut + h / 2)) / (s * Math.sin(pente(v.d)));
      v.x += dx * Math.cos(yaw) + dz * Math.sin(yaw); v.z += dz * Math.cos(yaw) - dx * Math.sin(yaw); v.d = borne(v.d * Math.max((x1 - x0) / l, (y1 - y0) / h) ** 0.85 * air ** 0.15, 5, 120);
    }
    decaler(vue.ox, vue.oy); placer(vue); return v;
  }
  const coins = (p, h0 = 0, h1 = 1) => [p.x0, p.x1].flatMap(x => [p.z0, p.z1].flatMap(z => [[x, h0, z], [x, h1, z]]));
  const ETAGE = [[-11.2, -0.3, 10.1], [11.2, -0.3, 10.1], [-10.7, 2.8, -9.7], [10.7, 2.8, -9.7], [-2.5, 3.4, -9.6], [2.5, 3.4, -9.6]];
  const versPiece = i => { const v = cadrer(coins(PIECES[i], 0, i === 'reunion' ? 1.6 : 1.4), 0, 1.04); return v; };
  function ensemble(vite) { mode = 'ensemble'; suivi = null; Object.assign(but, cadrer(ETAGE)); loin = but.d; if (vite) Object.assign(vue, but); }
  /* Suivre quelqu'un, avec « tient » mètres de décor visibles en hauteur, et parfois la personne qui lui parle. */
  let tient = 4.9, avecQui = null;
  const distance = u => { const m = lireMarges(), h = Math.max(120, H - m.haut - m.bas), l = Math.max(160, W - m.gauche - m.droite); return borne(H / (2 * Math.tan(FOV / 2) * Math.max(68, Math.min(h / u, l / (u * 0.72)))), 6, loin * 1.2); };
  function voir(id, u = 4.9, avec = null) { if (!persos[id]) return; mode = 'suivre'; suivi = id; tient = u; avecQui = avec; but.d = distance(u); but.yaw = 0; }
  function piece(i) { mode = 'piece'; suivi = null; ici = i; Object.assign(but, versPiece(i)); }
  let ici = null;
  const recadrer = () => { if (mode === 'ensemble') { Object.assign(but, cadrer(ETAGE)); loin = but.d; } else { loin = cadrer(ETAGE).d; if (mode === 'piece') Object.assign(but, versPiece(ici)); else if (mode === 'suivre') but.d = distance(tient); } };
  const rayon = new THREE.Raycaster(), plan = new THREE.Plane(new THREE.Vector3(0, 1, 0), 0), souris = new THREE.Vector2();
  const auSol = (x, y) => { placer(vue); souris.set(x / W * 2 - 1, 1 - y / H * 2); rayon.setFromCamera(souris, cam); return rayon.ray.intersectPlane(plan, new THREE.Vector3()); };
  const limiter = () => { but.x = borne(but.x, -11, 11); but.z = borne(but.z, -10, 11); };

  /* ---------- Souris, doigts et clavier ---------- */
  const doigts = new Map(); let geste = null, dernier = 0;
  const ou = e => { const r = toile.getBoundingClientRect(); return { x: e.clientX - r.left, y: e.clientY - r.top }; };
  const libre = () => { if (mode !== 'libre') { mode = 'libre'; suivi = null; Object.assign(but, { x: vue.x, z: vue.z, d: vue.d, yaw: vue.yaw }); } };
  toile.addEventListener('pointerdown', e => {
    const p = ou(e); doigts.set(e.pointerId, p); try { toile.setPointerCapture(e.pointerId); } catch {}
    if (doigts.size === 1) geste = { x: p.x, y: p.y, t: performance.now(), sol: auSol(p.x, p.y), bouge: false, tourne: e.button === 2 || e.button === 1 || e.shiftKey, yaw: but.yaw };
    else if (doigts.size === 2) { const [a, b] = [...doigts.values()]; libre(); geste = { deux: 1, bouge: true, e: Math.hypot(a.x - b.x, a.y - b.y), an: Math.atan2(b.y - a.y, b.x - a.x), d: but.d, yaw: but.yaw, sol: auSol((a.x + b.x) / 2, (a.y + b.y) / 2) }; }
  });
  const garder = (sol, x, y) => { const q = auSol(x, y); if (!q || !sol) return; vue.x += sol.x - q.x; vue.z += sol.z - q.z; but.x = vue.x; but.z = vue.z; limiter(); };
  toile.addEventListener('pointermove', e => {
    if (!doigts.has(e.pointerId)) { if (e.pointerType === 'mouse') survoler(ou(e)); return; } const p = ou(e); doigts.set(e.pointerId, p); if (!geste) return;
    if (geste.deux && doigts.size >= 2) { const [a, b] = [...doigts.values()], k = Math.hypot(a.x - b.x, a.y - b.y); vue.d = but.d = borne(geste.d * geste.e / Math.max(20, k), 6, loin * 1.2); vue.yaw = but.yaw = borne(geste.yaw + (Math.atan2(b.y - a.y, b.x - a.x) - geste.an), -0.95, 0.95); garder(geste.sol, (a.x + b.x) / 2, (a.y + b.y) / 2); reveiller(); return; }
    if (geste.deux) return;
    const dx = p.x - geste.x, dy = p.y - geste.y; if (!geste.bouge && Math.hypot(dx, dy) < 7) return;
    if (!geste.bouge) { geste.bouge = true; libre(); toile.classList.add('glisse'); }
    if (geste.tourne) { but.yaw = borne(geste.yaw - dx * 0.006, -0.95, 0.95); but.d = borne(but.d, 6, loin * 1.2); } else garder(geste.sol, p.x, p.y);
    reveiller();
  });
  const lever = e => {
    if (!doigts.delete(e.pointerId)) return; toile.classList.remove('glisse'); const g = geste;
    if (doigts.size === 1) { const [p] = doigts.values(); geste = { ...p, t: 0, sol: auSol(p.x, p.y), bouge: true, yaw: but.yaw }; return; } if (doigts.size) return; geste = null;
    if (!g || g.bouge || g.tourne || e.type === 'pointercancel' || performance.now() - g.t > 600) return;
    const id = agentSous(g.x, g.y); if (id) { surAgent(id); return; }
    const q = g.sol; if (!q) return; if (Math.hypot(q.x - decor.fusee.x, q.z - decor.fusee.z) < 1.1) decoller(); surSol(q.x, q.z);
  };
  toile.addEventListener('pointerup', lever); toile.addEventListener('pointercancel', lever);
  toile.addEventListener('contextmenu', e => e.preventDefault());
  toile.addEventListener('wheel', e => {
    e.preventDefault(); libre(); const p = ou(e), q = auSol(p.x, p.y), avant = but.d; but.d = borne(but.d * Math.exp(borne(e.deltaY * (e.deltaMode ? 18 : 1), -160, 160) * (e.ctrlKey ? 0.008 : 0.0021)), 6, loin * 1.2);
    if (q) { const k = but.d / avant; but.x = q.x + (but.x - q.x) * k; but.z = q.z + (but.z - q.z) * k; limiter(); } reveiller();
  }, { passive: false });
  const zoomer = k => { libre(); but.d = borne(but.d * k, 6, loin * 1.2); reveiller(); }, tourner = a => { libre(); but.yaw = borne(but.yaw + a, -0.95, 0.95); reveiller(); };
  /* Le personnage le plus proche du doigt, tête et corps compris. */
  function agentSous(x, y) {
    let mieux = null, min = 1; const s = echelle();
    for (const id of TOUS) { if (id === 'vous') continue; const a = vie.acteurs[id]; placer(vue); tmp.set(a.x, 0.95, a.z).project(cam); const dx = ((tmp.x + 1) / 2 * W - x) / Math.max(22, s * 0.5), dy = ((1 - tmp.y) / 2 * H - y) / Math.max(26, s * 0.85), d = dx * dx + dy * dy; if (d < min) { min = d; mieux = id; } }
    return mieux;
  }
  let survol = null; const survoler = p => { survol = agentSous(p.x, p.y); toile.style.cursor = survol ? 'pointer' : ''; };
  const echelle = () => H / (2 * Math.tan(FOV / 2) * vue.d);

  /* ---------- La fusée de Carl ---------- */
  let vol = null; const decoller = () => { if (!vol && decor.fusee) { vol = 0; reveiller(); } };
  function voler(dt) {
    if (vol === null) return; const f = decor.fusee; vol += dt; f.feu.visible = vol > 0.5 && vol < 9.4;
    const monte = Math.max(0, vol - 1.1), y = vol < 5 ? 0.9 * monte * monte * 1.6 : Math.max(0, 9.6 - vol) ** 2 * 1.3; f.objet.position.y = f.sol + (calme ? 0 : Math.min(26, y)); f.objet.position.x = f.x + (vol < 1.4 ? Math.sin(vol * 60) * 0.012 : 0); f.feu.scale.set(1, 0.8 + Math.sin(vol * 47) * 0.25, 1);
    if (vol > 9.8) { vol = null; f.feu.visible = false; f.objet.position.set(f.x, f.sol, f.z); }
  }

  /* ---------- Qualité : on allège si l'appareil peine ---------- */
  const NIVEAUX = petit ? [1.75, 1.4, 1.1, 0.85] : [2, 1.5, 1.2, 1]; let niveau = 0, mesure = [], figee = false;
  function figerOmbres() { figee = true; for (const id of TOUS) { persos[id].corps.castShadow = false; for (const o of Object.values(persos[id].objets)) o.castShadow = false; persos[id].ombre.material.opacity = 0.55; } rendu.shadowMap.autoUpdate = false; rendu.shadowMap.needsUpdate = true; }
  function regler() { rendu.setPixelRatio(Math.min(devicePixelRatio || 1, NIVEAUX[niveau])); taille(true); }
  function surveiller(ms) { mesure.push(ms); if (mesure.length < 50) return; const m = mesure.sort((a, b) => a - b)[30]; mesure = []; if (m > 27 && niveau < NIVEAUX.length - 1) { niveau++; if (!figee) figerOmbres(); regler(); } }
  function taille(force) { const w = toile.clientWidth || 1, h = toile.clientHeight || 1; if (!force && w === W && h === H) return; W = w; H = h; rendu.setSize(w, h, false); cam.aspect = w / h; cam.updateProjectionMatrix(); recadrer(); if (calme) Object.assign(vue, but); reveiller(); }

  /* ---------- Une image ---------- */
  let t = 0, avant = 0, actif = true, image = 0, reveil = 0, ferme = false; const reveiller = () => { reveil = performance.now() + 400; };
  function avancer(dt) {
    t += dt; vie.maj(dt); const m = lireMarges();
    if (mode === 'suivre' && suivi) { const a = vie.acteurs[suivi], b = avecQui && vie.acteurs[avecQui], k = b && Math.hypot(a.x - b.x, a.z - b.z) < 3.2 ? 0.5 : 0; but.x = a.x + (k ? (b.x - a.x) * k : 0); but.z = a.z + (k ? (b.z - a.z) * k : 0); }
    const k = calme || dt <= 0 ? 1 : 1 - Math.exp(-dt * (mode === 'libre' ? 12 : 3.6));
    for (const c of ['x', 'z', 'd', 'yaw']) vue[c] += (but[c] - vue[c]) * k;
    const kk = calme || dt <= 0 ? 1 : 1 - Math.exp(-dt * 6); vue.ox += ((m.droite - m.gauche) / 2 - vue.ox) * kk; vue.oy += ((m.bas - m.haut) / 2 - vue.oy) * kk; decaler(vue.ox, vue.oy); placer(vue);
    for (const id of TOUS) {
      const a = vie.acteurs[id], o = persos[id], vote = a.carton && a.geste === 'vote';
      o.racine.position.set(a.x, 0, a.z); o.racine.rotation.y = a.a;
      o.animer(calme ? 0 : dt, calme ? 0.6 : t, { geste: a.geste, assis: a.assis, vitesse: a.vitesse, parle: a.parle, objet: a.objet, regard: a.regard });
      if (vote && o.objets.carton) { poserLettre(o, a.carton); if (o.lettre.parent !== o.objets.carton) o.objets.carton.add(o.lettre); o.objets.carton.rotation.y = a.a - vue.yaw; }
      const col = id === choisi ? '#ffcf5c' : id === survol ? '#ffffff' : !vie.reunie && ETATS[a.etat], an = o.anneau; an.material.opacity += ((col ? 0.95 : 0) - an.material.opacity) * Math.min(1, dt * 8 || 1); if (col) an.material.color.set(col); const g = 1 + (calme ? 0 : Math.sin(t * 3.2) * 0.07); an.scale.set(g, 1, g); an.visible = an.material.opacity > 0.02;
    }
    decor.maj(t, dt, vie.ambiance()); voler(dt);
  }
  function etiqueter() {
    if (!calque) return; const s = echelle(), place = [], serre = s < 25, plafond = lireMarges().haut + 4;
    for (const id of TOUS) {
      const a = vie.acteurs[id], g = tags[id], o = persos[id]; tmp.set(a.x, (id === 'vous' ? 1.86 : 1.62) - (a.assis ? 0.07 : 0), a.z).project(cam); const x = (tmp.x + 1) / 2 * W, y = (1 - tmp.y) / 2 * H, vu = tmp.z < 1 && x > -60 && x < W + 60 && y > -20 && y < H + 60;
      const parle = vie.reunie?.parle === id, bulle = a.bulle && !vie.reunie ? a.bulle.texte : parle ? '…' : '', etat = vie.reunie ? (parle ? 'parle' : '') : a.etat === 'travail' || a.etat === 'attente' ? a.etat : '', montreNom = id !== 'vous' ? (!serre || etat || bulle || id === choisi || id === survol) : !serre && (s > 34 || a.vitesse > 0.1);
      if (g.texte !== bulle) { g.texte = bulle; g.bulle.textContent = bulle; g.e.classList.toggle('dit', !!bulle); g.e.classList.toggle('long', bulle.length > 34); g.h = bulle ? g.bulle.offsetHeight + 36 : 0; g.l = bulle ? g.bulle.offsetWidth / 2 + 6 : 0; }
      const classe = `${etat}|${montreNom}|${id === choisi}|${a.bulle?.genre || ''}`; if (g.etat !== classe) { g.etat = classe; g.e.dataset.etat = etat; g.e.dataset.genre = a.bulle?.genre || ''; g.e.classList.toggle('muet', !montreNom); g.e.classList.toggle('choisi', id === choisi); }
      if (g.vu !== vu) { g.vu = vu; g.e.style.display = vu ? '' : 'none'; } if (vu) place.push([y, x, a.z, g]);
    }
    place.sort((a, b) => b[0] - a[0]); // du plus bas au plus haut : on pousse vers le haut ce qui se chevauche
    place.forEach((p, i) => { let y = p[0]; for (let j = 0; j < i; j++) { const q = place[j]; if (Math.abs(q[1] - p[1]) < 58 && Math.abs(q[3].y - y) < 22) y = q[3].y - 22; } const g = p[3]; if (g.texte && y > plafond - 30) y = Math.max(y, plafond + g.h); g.y = y; g.x = p[1]; const dx = g.texte ? Math.round(borne(p[1], g.l, Math.max(g.l, W - g.l)) - p[1]) : 0; if (g.dx !== dx) { g.dx = dx; g.bulle.style.setProperty('--dx', dx + 'px'); } g.e.style.transform = `translate(${p[1].toFixed(1)}px,${y.toFixed(1)}px)`; g.e.style.zIndex = g.texte ? 500 : Math.round(200 + p[2] * 8); });
  }
  function boucle(maintenant) {
    if (ferme) return; image = requestAnimationFrame(boucle); if (!actif || document.hidden) { avant = 0; return; }
    if (calme && maintenant > reveil && maintenant - avant < 500) return;
    const ms = avant ? maintenant - avant : 16; avant = maintenant; const debut = performance.now(); avancer(Math.min(0.05, ms / 1000)); rendu.render(scene, cam); etiqueter(); if (!calme) surveiller(Math.max(ms > 200 ? 16 : ms, performance.now() - debut));
  }
  toile.addEventListener('webglcontextlost', e => { e.preventDefault(); ferme = true; cancelAnimationFrame(image); surPanne(); });
  const veille = new ResizeObserver(() => taille()); veille.observe(toile);

  /* Des portraits tirés des vrais personnages, pour les boutons. */
  function portraits(cote = 144) {
    const s = new THREE.Scene(), c = new THREE.PerspectiveCamera(24, 1, 0.1, 20), sortie = {}, toile2 = document.createElement('canvas'); toile2.width = toile2.height = cote; const x = toile2.getContext('2d');
    s.add(new THREE.HemisphereLight('#ffffff', '#ffd9b0', 2.1)); const l = new THREE.DirectionalLight('#fff4de', 1.9); l.position.set(2, 3, 4); s.add(l); rendu.setPixelRatio(1); rendu.setSize(cote, cote, false); cam.clearViewOffset();
    for (const id of TOUS) { const o = persos[id], parent = o.racine.parent; s.add(o.racine); o.racine.position.set(0, 0, 0); o.racine.rotation.y = 0.28; o.ombre.visible = false; o.anneau.visible = false; o.animer(0, 0.4, { geste: 'attend' }); const h = id === 'vous' ? 1.33 : 1.19; c.position.set(0, h + 0.1, id === 'vous' ? 2.55 : 2.05); c.lookAt(0, h, 0); x.fillStyle = TENUES[id].mur; x.fillRect(0, 0, cote, cote); rendu.render(s, c); x.drawImage(toile, 0, 0, cote, cote); sortie[id] = toile2.toDataURL('image/png'); o.ombre.visible = true; parent.add(o.racine); }
    return sortie;
  }
  const faces = portraits(petit ? 128 : 144);
  if (nuit) for (const id of TOUS) for (const o of [persos[id].corps, ...Object.values(persos[id].objets)]) o.material.color.setRGB(1.62, 1.32, 1.1); // éclairés par les lampes, comme le décor
  if (petit || calme) figerOmbres();
  regler(); ensemble(true); if (!calme) vue.d *= 1.35;
  return {
    faces, decor, persos, scene, camera: cam, demarrer() { avant = 0; if (!image) image = requestAnimationFrame(boucle); }, pause(p) { actif = !p; }, arreter() { ferme = true; cancelAnimationFrame(image); veille.disconnect(); rendu.dispose(); },
    ensemble, voir, piece, recadrer: () => { recadrer(); reveiller(); }, zoomer, tourner, decoller, choisir(id) { choisi = id; reveiller(); }, get mode() { return mode; }, get suivi() { return suivi; }, get yaw() { return vue.yaw; }, echelle,
    essai(dt, n = 1) { for (let i = 0; i < n; i++) avancer(dt); rendu.render(scene, cam); etiqueter(); return { triangles: rendu.info.render.triangles, passes: rendu.info.render.calls, mode, vue: { ...vue } }; },
  };
}
