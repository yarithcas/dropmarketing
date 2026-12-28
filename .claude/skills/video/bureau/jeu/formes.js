/* La pâte à modeler : des formes simples, fondues en un seul objet par matière.
   Un étage entier se dessine ainsi en quelques passes, ce qui reste fluide sur un téléphone. */
export function creerFormes(THREE) {
  const cache = new Map();
  const garder = (cle, faire) => { let g = cache.get(cle); if (!g) cache.set(cle, g = faire()); return g; };
  const F = {
    /* Boîte aux bords doux : les normales tournent au coin, la lumière accroche. */
    boite: (l, h, p, r = 0.03, s = 1) => garder(`boite${[l, h, p, r, s]}`, () => {
      const n = 2 * s + 1, g = new THREE.BoxGeometry(1, 1, 1, n, n, n), pos = g.attributes.position.array, nor = g.attributes.normal.array, d = 0.5 / n;
      r = Math.min(r, l / 2, h / 2, p / 2);
      const c = [l / 2 - r, h / 2 - r, p / 2 - r];
      for (let i = 0; i < pos.length; i += 3) {
        const v = [0, 1, 2].map(k => pos[i + k] - Math.sign(pos[i + k]) * d), L = Math.hypot(...v);
        for (let k = 0; k < 3; k++) { nor[i + k] = v[k] / L; pos[i + k] = c[k] * Math.sign(pos[i + k]) + nor[i + k] * r; }
      }
      return g;
    }),
    cyl: (haut, bas, h, n = 16) => garder(`cyl${[haut, bas, h, n]}`, () => new THREE.CylinderGeometry(haut, bas, h, n)),
    boule: (r, n = 14) => garder(`boule${[r, n]}`, () => new THREE.SphereGeometry(r, n, Math.round(n * 0.7))),
    calotte: (r, angle, n = 22) => garder(`calotte${[r, angle, n]}`, () => new THREE.SphereGeometry(r, n, 10, 0, Math.PI * 2, 0, angle)),
    gelule: (r, h, n = 10) => garder(`gelule${[r, h, n]}`, () => new THREE.CapsuleGeometry(r, h, 4, n)),
    tore: (r, e, arc = Math.PI * 2, n = 24) => garder(`tore${[r, e, arc, n]}`, () => new THREE.TorusGeometry(r, e, 8, n, arc)),
    tour: (points, n = 22) => garder(`tour${points}${n}`, () => new THREE.LatheGeometry(points.map(([x, y]) => new THREE.Vector2(x, y)), n)),
    /* Plaque horizontale aux coins arrondis, posée sur y = 0. */
    dalle: (l, p, h, rayon = 0.2, bord = 0.02) => garder(`dalle${[l, p, h, rayon, bord]}`, () => {
      bord = Math.min(bord, h / 2 - 0.001);
      const a = l / 2 - bord, b = p / 2 - bord, r = Math.min(rayon, a, b), s = new THREE.Shape();
      s.moveTo(-a + r, -b); s.lineTo(a - r, -b); s.quadraticCurveTo(a, -b, a, -b + r); s.lineTo(a, b - r); s.quadraticCurveTo(a, b, a - r, b); s.lineTo(-a + r, b); s.quadraticCurveTo(-a, b, -a, b - r); s.lineTo(-a, -b + r); s.quadraticCurveTo(-a, -b, -a + r, -b);
      const g = new THREE.ExtrudeGeometry(s, { depth: h - 2 * bord, bevelEnabled: true, bevelSize: bord, bevelThickness: bord, bevelSegments: 2, curveSegments: 8 });
      return g.rotateX(-Math.PI / 2).translate(0, bord, 0);
    }),
  };

  const M = new THREE.Matrix4(), N = new THREE.Matrix3(), V = new THREE.Vector3(), Q = new THREE.Quaternion(), E = new THREE.Euler(), S = new THREE.Vector3(), T = new THREE.Vector3(), K = new THREE.Color();
  const placer = (o, sortie) => sortie.compose(T.set(o.x || 0, o.y || 0, o.z || 0), Q.setFromEuler(E.set(o.rx || 0, o.ry || 0, o.rz || 0)), S.set(o.sx ?? o.e ?? 1, o.sy ?? o.e ?? 1, o.sz ?? o.e ?? 1));

  class Argile {
    constructor() { this.pos = []; this.nor = []; this.col = []; this.uv = []; this.idx = []; this.os = []; this.osCourant = 0; this.base = new THREE.Matrix4(); }
    /* Les formes suivantes suivent cet os (personnages seulement). */
    sur(os) { this.osCourant = os; return this; }
    /* Travaille dans un repère local : argile.dans({x, z, ry}, a => a.pose(…)). */
    dans(ou, faire) { const avant = this.base; this.base = avant.clone().multiply(placer(ou, M)); faire(this); this.base = avant; return this; }
    pose(geo, couleur, x = 0, y = 0, z = 0, plus) {
      const m = placer({ x, y, z, ...plus }, M).premultiply(this.base), p = geo.attributes.position, n = geo.attributes.normal, u = geo.attributes.uv, debut = this.pos.length / 3, envers = m.determinant() < 0;
      N.getNormalMatrix(m); K.set(couleur);
      for (let i = 0; i < p.count; i++) {
        V.fromBufferAttribute(p, i).applyMatrix4(m); this.pos.push(V.x, V.y, V.z);
        V.fromBufferAttribute(n, i).applyMatrix3(N).normalize(); this.nor.push(V.x, V.y, V.z);
        this.col.push(K.r, K.g, K.b); this.uv.push(u ? u.getX(i) : 0, u ? u.getY(i) : 0); this.os.push(this.osCourant, 0, 0, 0);
      }
      const k = geo.index ? geo.index.array : Array.from({ length: p.count }, (_, i) => i);
      for (let i = 0; i < k.length; i += 3) this.idx.push(debut + k[i], debut + k[envers ? i + 2 : i + 1], debut + k[envers ? i + 1 : i + 2]);
      return this;
    }
    /* Une image de la planche, à plat, tournée vers la caméra. « r » : [u0, v0, u1, v1]. */
    image(r, l, h, x, y, z, plus, couleur = '#ffffff') {
      const debut = this.uv.length / 2;
      this.pose(garder(`plan${[l, h]}`, () => new THREE.PlaneGeometry(l, h)), couleur, x, y, z, plus);
      for (let i = debut; i < this.uv.length / 2; i++) { this.uv[2 * i] = r[0] + (r[2] - r[0]) * this.uv[2 * i]; this.uv[2 * i + 1] = r[1] + (r[3] - r[1]) * this.uv[2 * i + 1]; }
      return this;
    }
    /* Assombrit un peu le bas des objets, comme une ombre de contact. */
    ancrer(hauteur = 0.45, force = 0.2) { for (let i = 0; i < this.pos.length; i += 3) { const y = this.pos[i + 1]; if (y < hauteur) { const f = 1 - force * (1 - Math.max(0, y) / hauteur); this.col[i] *= f; this.col[i + 1] *= f; this.col[i + 2] *= f; } } return this; }
    geometrie(avecImages, avecOs) {
      const g = new THREE.BufferGeometry();
      g.setAttribute('position', new THREE.Float32BufferAttribute(this.pos, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(this.nor, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(this.col, 3));
      if (avecImages) g.setAttribute('uv', new THREE.Float32BufferAttribute(this.uv, 2));
      if (avecOs) { g.setAttribute('skinIndex', new THREE.Uint16BufferAttribute(this.os, 4)); g.setAttribute('skinWeight', new THREE.Float32BufferAttribute(this.os.map((_, i) => i % 4 ? 0 : 1), 4)); }
      g.setIndex(this.idx);
      return g;
    }
    objet(matiere, ombre = true) {
      const o = new THREE.Mesh(this.geometrie(!!matiere.map), matiere); o.castShadow = ombre; o.receiveShadow = true;
      return o;
    }
  }
  return { F, Argile };
}

/* Un hasard qui se répète : le décor est le même à chaque visite. */
export const hasard = graine => () => { graine = (graine + 0x6d2b79f5) | 0; let t = Math.imul(graine ^ (graine >>> 15), 1 | graine); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
